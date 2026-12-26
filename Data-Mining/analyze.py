"""Reproduce the Uijeongbu parking-enforcement analysis from the public CSV."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from threadpoolctl import threadpool_limits


ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "data" / "uijeongbu_parking_20260612.csv"
SOURCE = "https://www.data.go.kr/en/data/15017431/fileData.do"
FIELDS = {
    "단속일시": "timestamp",
    "단속장소": "location",
    "단속구분": "method",
    "위도": "latitude",
    "경도": "longitude",
}
METHOD_LABELS = {
    "고정형CCTV": "Fixed CCTV",
    "차량형CCTV": "Vehicle CCTV",
    "민원신고": "Citizen reports",
    "인력단속": "Manual",
}
METHODS = list(METHOD_LABELS.values())
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HOURS = list(range(24))
CANDIDATE_K = range(2, 9)
MIN_RECORDS = 20
STABILITY_ROUNDS = 12
SEED = 20242009


def load_data(path):
    raw = pd.read_csv(path, encoding="cp949", dtype="string")
    if set(raw.columns) != set(FIELDS):
        raise ValueError(f"Unexpected CSV columns: {raw.columns.tolist()}")
    raw = raw.rename(columns=FIELDS)
    duplicate = raw.duplicated()

    data = raw.copy()
    data["timestamp"] = pd.to_datetime(
        data["timestamp"].str.strip(), format="%Y-%m-%d %H:%M", errors="coerce"
    )
    data["method"] = data["method"].str.strip().map(METHOD_LABELS)
    for coordinate in ("latitude", "longitude"):
        data[coordinate] = pd.to_numeric(data[coordinate], errors="coerce")
    data["coordinate_pair"] = data["latitude"].between(-90, 90) & data["longitude"].between(-180, 180)
    data["coordinate_pair"] = data["coordinate_pair"].fillna(False)
    data["duplicate"] = duplicate

    valid = data["method"].notna() & data["timestamp"].notna()
    audit = {
        "source": SOURCE,
        "bytes": path.stat().st_size,
        "rows": len(raw),
        "columns": len(raw.columns),
        "missing_location": int(raw["location"].isna().sum()),
        "missing_latitude": int(raw["latitude"].isna().sum()),
        "missing_longitude": int(raw["longitude"].isna().sum()),
        "valid_coordinate_pairs": int(data["coordinate_pair"].sum()),
        "invalid_timestamp": int(data["timestamp"].isna().sum()),
        "unmapped_method": int(data["method"].isna().sum()),
        "exact_duplicate_rows": int(duplicate.sum()),
        "excluded_invalid": int((~valid).sum()),
    }
    with path.open("rb") as file:
        audit["sha256"] = hashlib.file_digest(file, "sha256").hexdigest()

    data = data.loc[valid].assign(
        date=lambda part: part["timestamp"].dt.normalize(),
        hour=lambda part: part["timestamp"].dt.hour,
        weekday=lambda part: part["timestamp"].dt.day_of_week,
        year=lambda part: part["timestamp"].dt.year,
    )
    if data.empty:
        raise ValueError("The CSV has no records with a usable timestamp and enforcement method.")
    return data, audit


def comparable_dates(dates):
    """Match Jan 1 through Jun 11 across years using common calendar dates."""
    month_day = dates.month * 100 + dates.day
    return (month_day <= 611) & (month_day != 229)


def exploratory_tables(data, audit, output):
    calendar = pd.date_range(data["date"].min(), data["date"].max(), name="date")
    audit.update(
        first_timestamp=str(data["timestamp"].min()),
        last_timestamp=str(data["timestamp"].max()),
        calendar_days=len(calendar),
        dates_with_records=int(data["date"].nunique()),
    )
    by_method = data.groupby("method").agg(
        records=("timestamp", "size"),
        geocoded=("coordinate_pair", "sum"),
        duplicates=("duplicate", "sum"),
        dates=("date", "nunique"),
    ).reindex(METHODS, fill_value=0)
    by_method["percent_all"] = 100 * by_method["records"] / len(data)
    by_method.to_csv(output / "method_audit.csv")

    hourly = data.groupby(["hour", "method"]).size().unstack(fill_value=0)
    hourly = hourly.reindex(index=HOURS, columns=METHODS, fill_value=0)
    hourly["All methods"] = hourly.sum(axis=1)
    hourly.to_csv(output / "hourly_counts.csv")
    hourly.div(hourly.sum()).to_csv(output / "hourly_shares.csv")

    weekday = data.groupby(["weekday", "method"]).size().unstack(fill_value=0)
    weekday = weekday.reindex(index=range(7), columns=METHODS, fill_value=0)
    exposure = pd.Series(calendar.day_of_week).value_counts().reindex(range(7), fill_value=0)
    weekday["calendar_dates"] = exposure.to_numpy()
    weekday.index = pd.Index(WEEKDAYS, name="weekday")
    weekday.to_csv(output / "weekday_counts.csv")
    weekday[METHODS].div(weekday["calendar_dates"], axis=0).to_csv(
        output / "weekday_mean_per_date.csv"
    )

    monthly = data.groupby([data["date"].dt.to_period("M"), "method"]).size().unstack(fill_value=0)
    months = calendar.to_period("M")
    monthly = monthly.reindex(index=months.unique(), columns=METHODS, fill_value=0)
    monthly["calendar_dates"] = months.value_counts().sort_index().to_numpy()
    monthly.index.name = "month"
    monthly.to_csv(output / "monthly_counts.csv")

    matched = data.loc[comparable_dates(pd.DatetimeIndex(data["date"]))]
    matched_counts = matched.groupby(["year", "method"]).size().unstack(fill_value=0)
    matched_counts = matched_counts.reindex(columns=METHODS, fill_value=0)
    matched_exposure = pd.Series(calendar[comparable_dates(calendar)].year).value_counts()
    matched_counts["calendar_dates"] = matched_exposure.reindex(matched_counts.index)
    matched_counts["All methods"] = matched_counts[METHODS].sum(axis=1)
    matched_counts.to_csv(output / "matched_period_counts.csv")
    matched_counts.drop(columns="calendar_dates").div(
        matched_counts["calendar_dates"], axis=0
    ).to_csv(output / "matched_period_mean_per_date.csv")
    data.groupby(["year", "method"]).size().unstack(fill_value=0).reindex(
        columns=METHODS, fill_value=0
    ).assign(All_methods=lambda table: table.sum(axis=1)).to_csv(output / "yearly_counts.csv")


def daily_profiles(data):
    counts = data.groupby(["date", "method", "hour"]).size().unstack(fill_value=0)
    counts = counts.reindex(columns=HOURS, fill_value=0)
    totals = counts.sum(axis=1).rename("records")
    return counts.div(totals, axis=0), totals


def fit_model(profiles, k, seed=SEED):
    return KMeans(n_clusters=k, random_state=seed, n_init=30).fit(profiles)


def date_splits(profiles):
    dates = profiles.index.get_level_values("date")
    unique = dates.unique().to_numpy()
    rng = np.random.default_rng(SEED)
    for _ in range(STABILITY_ROUNDS):
        permuted = rng.permutation(unique)
        n_test = round(0.15 * len(unique))
        test_dates, pool = permuted[:n_test], permuted[n_test:]
        n_train = round(0.80 * len(pool))
        first = rng.choice(pool, size=n_train, replace=False)
        second = rng.choice(pool, size=n_train, replace=False)
        yield dates.isin(first), dates.isin(second), dates.isin(test_dates)


def model_selection(profiles, output):
    splits = list(date_splits(profiles))
    rows = []
    stability_rows = []
    for k in CANDIDATE_K:
        model = fit_model(profiles, k)
        replicates = []
        for trial, (first, second, compare) in enumerate(splits, start=1):
            models = [fit_model(profiles.loc[mask], k, SEED + trial) for mask in (first, second)]
            held_out = profiles.loc[compare]
            labels = [replicate.predict(held_out) for replicate in models]
            ari = adjusted_rand_score(*labels)
            replicates.append(ari)
            stability_rows.append({"k": k, "trial": trial, "eval_profiles": len(held_out), "ari": ari})
        counts = np.bincount(model.labels_, minlength=k)
        rows.append(
            {
                "k": k,
                "silhouette": silhouette_score(profiles, model.labels_),
                "stability_ari_mean": np.mean(replicates),
                "stability_ari_sd": np.std(replicates, ddof=1),
                "smallest_cluster": counts.min(),
                "distortion": model.inertia_ / len(profiles),
            }
        )
    metrics = pd.DataFrame(rows)
    metrics.to_csv(output / "model_selection.csv", index=False)
    pd.DataFrame(stability_rows).to_csv(output / "stability_trials.csv", index=False)
    return int(metrics.loc[metrics["silhouette"].idxmax(), "k"])


def split_profiles(profiles, totals, minimum):
    active = profiles.loc[totals >= minimum]
    is_development = active.index.get_level_values("date").year <= 2025
    return active.loc[is_development], active.loc[~is_development]


def ordered_clusters(model):
    # Number profiles by peak hour so the identifiers read in time-of-day order.
    peaks = model.cluster_centers_.argmax(axis=1)
    return np.argsort(peaks, kind="stable")


def assignments(profiles, totals, model, order, period):
    numbers = np.empty(len(order), dtype=int)
    numbers[order] = np.arange(1, len(order) + 1)
    membership = totals.reindex(profiles.index).to_frame()
    membership["weekday"] = pd.Categorical.from_codes(
        profiles.index.get_level_values("date").day_of_week, categories=WEEKDAYS, ordered=True
    )
    membership["cluster"] = numbers[model.predict(profiles)]
    membership["distance_to_centroid"] = model.transform(profiles).min(axis=1)
    membership["period"] = period
    return membership


def squared_loss(profiles, prototypes):
    return float(np.square(profiles.to_numpy() - prototypes).sum(axis=1).mean())


def evaluate(development, future, totals, model, order, output):
    training_assignments = assignments(development, totals, model, order, "2024–2025")
    future_assignments = assignments(future, totals, model, order, "2026")
    members = pd.concat([training_assignments, future_assignments])
    members.to_csv(output / "profile_assignments.csv")
    tags = members.reset_index()
    tags["day_type"] = np.where(tags["date"].dt.day_of_week < 5, "Weekday", "Weekend")
    tags.groupby(["period", "method", "day_type", "cluster"]).size().unstack(
        fill_value=0
    ).to_csv(output / "cluster_day_types.csv")
    centroids = pd.DataFrame(
        model.cluster_centers_[order], index=pd.Index(range(1, len(order) + 1), name="cluster"),
        columns=HOURS,
    )
    centroids.to_csv(output / "cluster_centroids.csv")
    for period, subset in members.groupby("period", sort=False):
        tags = subset.reset_index()
        by_method = pd.crosstab(tags["cluster"], tags["method"]).reindex(
            index=centroids.index, columns=METHODS, fill_value=0
        )
        by_weekday = pd.crosstab(tags["cluster"], tags["weekday"]).reindex(
            index=centroids.index, columns=WEEKDAYS, fill_value=0
        )
        tag = "development" if period == "2024–2025" else "holdout"
        by_method.to_csv(output / f"cluster_methods_{tag}.csv")
        by_weekday.to_csv(output / f"cluster_weekdays_{tag}.csv")

    method_means = development.groupby(level="method").mean()
    rows = []
    for period, profiles in [("development", development), ("holdout", future)]:
        labels = model.predict(profiles)
        methods = profiles.index.get_level_values("method")
        rows.append(
            {
                "period": period,
                "profiles": len(profiles),
                "dates": profiles.index.get_level_values("date").nunique(),
                "silhouette": silhouette_score(profiles, labels),
                "global_mean_loss": squared_loss(profiles, development.mean().to_numpy()),
                "method_mean_loss": squared_loss(profiles, method_means.loc[methods].to_numpy()),
                "kmeans_loss": squared_loss(profiles, model.cluster_centers_[labels]),
            }
        )
    pd.DataFrame(rows).to_csv(output / "evaluation.csv", index=False)


def coverage(totals, output):
    table = totals.to_frame()
    table["eligible"] = table["records"].ge(MIN_RECORDS)
    table["eligible_records"] = table["records"].where(table["eligible"], 0)
    table.groupby([table.index.get_level_values("date").year, "method"]).agg(
        observed_profiles=("records", "size"),
        eligible_profiles=("eligible", "sum"),
        observed_records=("records", "sum"),
        eligible_records=("eligible_records", "sum"),
    ).rename_axis(index=["year", "method"]).to_csv(output / "profile_coverage.csv")


def sensitivity(data, profiles, totals, development, future, model, k, output):
    deduplicated, dedup_totals = daily_profiles(data.loc[~data["duplicate"]])
    matched = comparable_dates(profiles.index.get_level_values("date"))
    scenarios = [
        ("Drop exact duplicate rows", deduplicated, dedup_totals, MIN_RECORDS),
        ("Minimum 10 records", profiles, totals, 10),
        ("Minimum 40 records", profiles, totals, 40),
        ("Match Jan 1–Jun 11", profiles.loc[matched], totals.loc[matched], MIN_RECORDS),
    ]
    results = []
    for name, scenario_profiles, scenario_totals, minimum in scenarios:
        train, test = split_profiles(scenario_profiles, scenario_totals, minimum)
        refit = fit_model(train, k)
        row = {"scenario": name, "development_profiles": len(train), "holdout_profiles": len(test)}
        for period, original, revised in [("development", development, train), ("holdout", future, test)]:
            common = original.index.intersection(revised.index)
            before, after = original.loc[common], revised.loc[common]
            row[f"{period}_shared"] = len(common)
            row[f"{period}_ari"] = adjusted_rand_score(model.predict(before), refit.predict(after))
        results.append(row)
    pd.DataFrame(results).to_csv(output / "sensitivity.csv", index=False)


def run(csv_path, output):
    output.mkdir(parents=True, exist_ok=True)
    data, audit = load_data(csv_path)
    exploratory_tables(data, audit, output)
    profiles, totals = daily_profiles(data)
    coverage(totals, output)
    development, future = split_profiles(profiles, totals, MIN_RECORDS)
    with threadpool_limits(limits=1):
        k = model_selection(development, output)
        model = fit_model(development, k)
        order = ordered_clusters(model)
        evaluate(development, future, totals, model, order, output)
        sensitivity(data, profiles, totals, development, future, model, k, output)
    audit.update(
        selected_k=k,
        min_records=MIN_RECORDS,
        development_profiles=len(development),
        holdout_profiles=len(future),
        first_holdout_date=str(future.index.get_level_values("date").min().date()),
        last_holdout_date=str(future.index.get_level_values("date").max().date()),
        stability_trials=STABILITY_ROUNDS,
        random_seed=SEED,
    )
    (output / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Analyzed {len(data):,} records. Selected k={k}. Results written to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    options = parser.parse_args()
    run(options.csv, options.output)
