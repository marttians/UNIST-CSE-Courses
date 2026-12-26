"""Build English final slides and the shorter in-class deck."""

import argparse
import json
from pathlib import Path

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

from analyze import ROOT, SOURCE
from figures import (
    BLUE, GRID, INK, MUTED, PAPER, RUST, TEAL,
    centroids, fixed_cctv, hourly, loss, monthly, read_table, selection, weekday, plt,
)


PRESENTATION = ROOT / "presentation"
ORAL_SLIDES = {1, 2, 3, 5, 7, 9, 11}
SLIDE_SIZE = (40 / 3, 7.5)
DARK = "#142B43"
LIGHT = "#D6E5EE"
PALE = "#E7F0F3"


def write(fig, x, y, content, size=15, color=INK, weight="normal", **kwargs):
    return fig.text(
        x, y, content, fontsize=size, color=color, weight=weight, va="top",
        linespacing=1.4, **kwargs,
    )


def rule(fig, x, y, width, color=GRID, thickness=.0016):
    return fig.add_artist(
        Rectangle((x, y), width, thickness, transform=fig.transFigure, color=color, lw=0)
    )


def panel(fig, x, y, width, height, color="white"):
    fig.add_artist(
        Rectangle((x, y), width, height, transform=fig.transFigure, facecolor=color,
                  edgecolor="none", zorder=-1)
    )


def header(section, title, subtitle):
    fig = plt.figure(figsize=SLIDE_SIZE, facecolor=PAPER)
    write(fig, .055, .919, section.upper(), 10.5, TEAL, "bold")
    write(fig, .055, .862, title, 31, INK, "bold")
    write(fig, .055, .772, subtitle, 13.2, MUTED)
    return fig


def footer(fig, page, total, dark=False):
    color = LIGHT if dark else MUTED
    return [
        rule(fig, .055, .077, .89, "#496277" if dark else GRID),
        write(fig, .055, .053, "CSE304  /  UNIST  /  20242009", 8.5, color),
        write(fig, .945, .053, f"{page:02d} / {total:02d}", 8.5, color, ha="right"),
    ]


def cover(results):
    info = json.loads((results / "audit.json").read_text(encoding="utf-8"))
    fig = plt.figure(figsize=SLIDE_SIZE, facecolor=DARK)
    rule(fig, .055, .823, .095, "#55D0C2", .006)
    write(fig, .055, .91, "UNIST  /  CSE304  /  FINAL PROJECT", 11, LIGHT, "bold")
    write(fig, .055, .758, "Parking enforcement\nin Uijeongbu", 52, "white", "bold")
    write(fig, .057, .485, "Hourly patterns across enforcement methods", 18, LIGHT)
    write(fig, .057, .391, "How do recorded violations vary by method, and which\ndaily profiles recur in a later period?", 16, "white")
    write(fig, .057, .203, f"{info['rows']:,} records", 14, "#55D0C2", "bold")
    write(fig, .245, .203, "Jan 2024 – Jun 2026", 14, LIGHT)
    return fig


def data_quality(results):
    audit = json.loads((results / "audit.json").read_text(encoding="utf-8"))
    methods = read_table(results, "method_audit")
    fig = header(
        "Data and preparation", "A citywide log with uneven coordinate coverage",
        "Uijeongbu City  ·  Korean Public Data Portal  ·  dataset 15017431  ·  CP949 CSV",
    )
    panel(fig, .055, .273, .455, .421)
    columns = [(.075, "Enforcement method", "left"), (.373, "Records", "right"), (.485, "Share", "right")]
    for x, label, align in columns:
        write(fig, x, .655, label, 12.5, TEAL, "bold", ha=align)
    rule(fig, .075, .608, .410)
    for index, (method, row) in enumerate(methods.iterrows()):
        y = .581 - index * .057
        write(fig, .075, y, method, 13)
        write(fig, .373, y, f"{int(row['records']):,}", 13, ha="right")
        write(fig, .485, y, f"{row['percent_all']:.2f}%", 13, ha="right")
    rule(fig, .075, .369, .410)
    write(fig, .075, .340, "Total", 13, INK, "bold")
    write(fig, .373, .340, f"{audit['rows']:,}", 13, INK, "bold", ha="right")
    write(fig, .485, .340, f"{methods['percent_all'].sum():.2f}%", 13, INK, "bold", ha="right")

    missing_coordinates = audit["rows"] - audit["valid_coordinate_pairs"]
    write(fig, .550, .648, "Data quality", 15, TEAL, "bold")
    write(
        fig, .550, .590,
        f"{missing_coordinates:,} rows ({100 * missing_coordinates / audit['rows']:.1f}%) lack usable coordinates.\n"
        f"Vehicle CCTV accounts for {methods.loc['Vehicle CCTV', 'geocoded']:,}\n"
        f"of the {audit['valid_coordinate_pairs']:,} geocoded rows.",
        12.5, MUTED,
    )
    write(
        fig, .550, .449,
        f"The fields are timestamp, location, method,\nlatitude and longitude. {audit['missing_location']} locations were blank.\n"
        "Rows with missing coordinates stayed\nin the temporal analysis.",
        12.5, MUTED,
    )
    write(
        fig, .055, .232,
        f"The main fit kept {audit['exact_duplicate_rows']:,} exact repeats. With minute-level timestamps and no event ID,\n"
        "distinct events can share the same recorded fields. Slide 10 tests removing exact repeats.",
        11.8, MUTED,
    )
    write(fig, .055, .120, "Source  ·  data.go.kr/en/data/15017431/fileData.do", 10.4, BLUE, url=SOURCE)
    return fig


def temporal_patterns(results):
    counts = read_table(results, "hourly_counts")
    fixed_peak, vehicle_peak, citizen_peak = counts[
        ["Fixed CCTV", "Vehicle CCTV", "Citizen reports"]
    ].idxmax()
    figures = [(.078, hourly, "Hourly recording profiles"), (.548, weekday, "Weekday recording levels")]
    fig = header(
        "Exploratory analysis", "Recording patterns vary by hour and method",
        f"Peak hours  ·  Fixed CCTV {fixed_peak:02d}:00  ·  Vehicle CCTV {vehicle_peak:02d}:00"
        f"  ·  Citizen reports {citizen_peak:02d}:00",
    )
    for x, draw, title in figures:
        write(fig, x - .023, .684, title, 15, INK, "bold")
        draw(fig.add_axes([x + .025, .255, .379, .324]), results)
    panel(fig, .055, .125, .890, .075, PALE)
    peak = counts["All methods"].idxmax()
    write(
        fig, .071, .176,
        f"Overall peak  {peak:02d}:00 ({counts.loc[peak, 'All methods']:,} records)    "
        "·    Vehicle CCTV logged just 6 weekend records in the full file.",
        12, DARK, "bold",
    )
    return fig


def collection_trend(results):
    rates = read_table(results, "matched_period_mean_per_date")
    fig = header(
        "Exploratory analysis", "Recording volume changed over time",
        "Daily averages account for month length. The shaded period marks the available 2026 data.",
    )
    monthly(fig.add_axes([.111, .196, .564, .463]), results)
    panel(fig, .719, .184, .226, .485)
    write(fig, .740, .626, "Matched periods", 15, INK, "bold")
    write(fig, .740, .570, "Jan 1–Jun 11  ·  162 dates each", 10.8, MUTED)
    for index, (year, rate) in enumerate(rates["All methods"].items()):
        y = .501 - index * .088
        write(fig, .740, y, str(year), 13.5, MUTED)
        write(fig, .922, y, f"{rate:.0f} / day", 16, BLUE, "bold", ha="right")
    write(fig, .740, .229, "Feb 29 omitted.", 10, MUTED)
    return fig


def model_design(results):
    audit = json.loads((results / "audit.json").read_text(encoding="utf-8"))
    fig = header(
        "Task and method", "Cluster the shape of each day’s recording",
        "Each date–method pair becomes a profile of 24 hourly shares.",
    )
    panel(fig, .055, .490, .890, .203, PALE)
    write(fig, .075, .658, "Hourly-share normalization", 14, TEAL, "bold")
    write(fig, .075, .579, r"$p_{d,m,h}=\frac{n_{d,m,h}}{\sum_{j=0}^{23} n_{d,m,j}},\quad h=0,\ldots,23$", 21, DARK)
    write(
        fig, .547, .633,
        r"$n_{d,m,h}$ counts records on date $d$ for method $m$ in hour $h$."
        "\nHours with no records get zero. The shares sum to one.",
        12, MUTED,
    )
    for x, title, body in [
        (.055, "Compare timing", "Shares put high- and low-volume\ndays on the same scale."),
        (.357, f"At least {audit['min_records']} records", "A few entries can dominate small\nprofiles. This cutoff limits that effect."),
        (.659, "Euclidean K-means", "Euclidean distance compares hourly\nshares. Means give readable profiles."),
    ]:
        panel(fig, x, .286, .286, .165)
        write(fig, x + .016, .426, title, 14, TEAL, "bold")
        write(fig, x + .016, .375, body, 11.7, MUTED)
    rule(fig, .055, .253, .89)
    write(fig, .055, .225, "2024–2025 development", 14, INK, "bold")
    write(fig, .055, .173, f"{audit['development_profiles']:,} profiles to select k and fit centroids.", 11.8, MUTED)
    write(fig, .551, .225, "Jan–Jun 2026 temporal holdout", 14, INK, "bold")
    write(fig, .551, .173, f"{audit['holdout_profiles']:,} profiles to test transfer to later dates.\nCentroids stay fixed during evaluation.", 11.8, MUTED)
    return fig


def choose_k(results):
    metrics = read_table(results, "model_selection")
    best_k = metrics["silhouette"].idxmax()
    best = metrics.loc[best_k]
    trials = read_table(results, "stability_trials").loc[best_k, "ari"]
    perfect_rounds = trials.eq(1).sum()
    fig = header(
        "Model selection", "Two clusters give the clearest split",
        "The development sample was used to compare k = 2 through 8.",
    )
    selection(fig.add_axes([.115, .213, .504, .432]), results)
    panel(fig, .673, .185, .272, .484)
    write(fig, .695, .630, f"{best['silhouette']:.3f} silhouette", 19, BLUE, "bold")
    write(fig, .695, .567, "Highest among the tested values.\nIt indicates moderate separation\nfor this data.", 11.6, MUTED)
    write(fig, .695, .418, f"ARI = 1 in {perfect_rounds}/{trials.size} rounds", 16, TEAL, "bold")
    write(fig, .695, .352, "ARI measures assignment stability.\nTwo refits label the same held-out\ndevelopment dates in each round.\nError bars show ±1 standard deviation.", 11.1, MUTED)
    return fig


def discovered_profiles(results):
    methods = read_table(results, "cluster_methods_development")
    fig = header(
        "Discovered patterns", "One profile peaks by day, the other at 20:00",
        "Centroids average the hourly shares of their assigned development profiles.",
    )
    centroids(fig.add_axes([.112, .213, .504, .432]), results)
    panel(fig, .664, .185, .281, .486)
    write(fig, .684, .631, "Development profiles", 15, INK, "bold")
    for cluster, color, name, y in [
        (1, TEAL, "Daytime", .553),
        (2, RUST, "Evening-weighted", .388),
    ]:
        row = methods.loc[cluster]
        write(fig, .684, y, f"{name}  ·  {row.sum():,}", 13.6, color, "bold")
        write(
            fig, .684, y - .051,
            f"{row['Fixed CCTV']} fixed  /  {row['Vehicle CCTV']} vehicle\n{row['Citizen reports']} citizen reports",
            11.5, MUTED,
        )
    return fig


def fixed_patterns(results):
    fig = header(
        "Cluster interpretation", "Fixed CCTV contributes to both profiles",
        "Every eligible fixed-camera weekend profile was assigned to the daytime cluster in both periods.",
    )
    fixed_cctv(fig.add_axes([.257, .239, .65, .405]), results)
    write(fig, .055, .151, "In 2026, 108 of 114 eligible fixed-camera weekdays fell in the evening-weighted cluster.", 12, MUTED)
    return fig


def later_evaluation(results):
    scores = read_table(results, "evaluation")
    later = scores.loc["holdout"]
    fig = header(
        "Holdout evaluation", "Method averages fit 2026 more closely",
        "All prototypes were built on 2024–2025. Lower squared distance means a closer reconstruction.",
    )
    loss(fig.add_axes([.110, .222, .467, .412]), results)
    panel(fig, .635, .186, .31, .485)
    write(fig, .655, .635, "2026 mean squared distance", 13.5, TEAL, "bold")
    for y, name, value in [
        (.579, "Global mean", later["global_mean_loss"]),
        (.531, "Method means", later["method_mean_loss"]),
        (.483, "K-means", later["kmeans_loss"]),
    ]:
        highlight = name == "Method means"
        weight = "bold" if highlight else "normal"
        write(fig, .655, y, name, 12.2, INK, weight)
        write(fig, .920, y, f"{value:.5f}", 12.2, TEAL if highlight else INK, weight, ha="right")
    rule(fig, .655, .438, .265)
    write(fig, .655, .403, "Three method means use the known\nenforcement method. K-means uses two\ncentroids to find recurring hourly profiles.", 11.25, MUTED)
    write(fig, .655, .253, f"Holdout silhouette  ·  {later['silhouette']:.3f}", 11, BLUE, "bold")
    return fig


def robustness(results):
    robustness_table = read_table(results, "sensitivity")
    fig = header(
        "Sensitivity analysis", "Cluster assignments held across four checks",
        "Each variant refits K-means on 2024–2025. ARI compares shared date–method pairs within each period.",
    )
    panel(fig, .055, .249, .890, .434)
    write(fig, .077, .580, "Variant", 12, TEAL, "bold")
    write(fig, .556, .643, "2024–2025 development", 12, TEAL, "bold", ha="center")
    write(fig, .818, .643, "Jan–Jun 2026 holdout", 12, TEAL, "bold", ha="center")
    for x, title in [(.491, "Shared pairs"), (.618, "ARI"), (.760, "Shared pairs"), (.879, "ARI")]:
        write(fig, x, .580, title, 11, MUTED, ha="center")
    rule(fig, .077, .540, .849)
    for i, (scenario, values) in enumerate(robustness_table.iterrows()):
        y = .517 - i * .067
        write(fig, .077, y, scenario, 13, INK)
        for period, count_x, ari_x in [("development", .491, .618), ("holdout", .760, .879)]:
            write(fig, count_x, y, f"{int(values[f'{period}_shared']):,}", 13, ha="center")
            write(fig, ari_x, y, f"{values[f'{period}_ari']:.17g}", 12, TEAL, "bold", ha="center")
    write(fig, .055, .199, "ARI = 1 means identical grouping of shared pairs. Centroid shapes can still shift.", 11.7, MUTED)
    write(fig, .055, .143, "The matched window ends June 11 each year and excludes February 29.", 11.7, MUTED)
    return fig


def conclusions(_results):
    fig = header(
        "Conclusions", "Enforcement channels shape the observed peaks",
        "The split captures when different channels record violations, with overlap across methods.",
    )
    blocks = [
        ("What recurred", "Daytime and evening-weighted profiles persisted in the 2026 holdout.\nFixed-camera weekends consistently followed the daytime profile."),
        ("What limits interpretation", "The data record detected or reported events. Enforcement exposure and the\nunderlying number of parking violations are unknown, and 2026 ends in June."),
        ("What to measure next", "Use camera operating hours, patrol schedules and independent parking counts\nto distinguish enforcement activity from underlying violation rates."),
    ]
    for y, (label, description) in zip([.665, .493, .321], blocks):
        rule(fig, .055, y + .026, .89)
        write(fig, .055, y, label, 15, TEAL, "bold")
        write(fig, .337, y, description, 13, MUTED)
    return fig


def disclosure(_results):
    fig = header(
        "Appendix", "LLM Usage",
        "The proposal set the research question and planned the hourly profiles and K-means analysis.",
    )
    blocks = [
        ("Usage Overview", "OpenAI Codex assisted with Python implementation, debugging, statistical\ncalculations, charts, slide formatting and the narration draft."),
        ("Representative Interactions", "Using the proposal and course brief, Codex helped turn the plan into Python\ncode, fit K-means, compute silhouette and ARI, and build the charts and baselines.\nCodex also reran the pipeline and independently checked counts and metrics."),
        ("Student Verification", "I reran the analysis pipeline, inspected the intermediate data and hourly profiles,\nverified the clustering metrics, and reviewed the interpretation of the results."),
        ("Critical Reflection", "The method-average baseline had lower reconstruction error in 2026.\nThat result limits the K-means claim to describing recurring patterns."),
    ]
    for y, (label, description) in zip([.681, .548, .413, .247], blocks):
        rule(fig, .055, y + .022, .89)
        write(fig, .055, y, label, 13.3, TEAL, "bold")
        write(fig, .337, y, description, 12, MUTED)
    return fig


SLIDES = [
    cover, data_quality, temporal_patterns, collection_trend, model_design, choose_k,
    discovered_profiles, fixed_patterns, later_evaluation, robustness, conclusions, disclosure,
]


def build(results, output, frames):
    output.mkdir(parents=True, exist_ok=True)
    if frames:
        frames.mkdir(parents=True, exist_ok=True)
    jobs = list(enumerate(SLIDES, 1))
    metadata = {"Title": "Parking enforcement in Uijeongbu", "Subject": "UNIST CSE304 final project"}
    with (
        PdfPages(output / "Final Slides.pdf", metadata=metadata) as full,
        PdfPages(output / "In-Class Slides.pdf", metadata=metadata) as oral,
    ):
        for number, draw in jobs:
            fig = draw(results)
            page = footer(fig, number, len(jobs), dark=number == 1)
            full.savefig(fig, facecolor=fig.get_facecolor())
            if frames:
                fig.savefig(frames / f"slide-{number:02d}.jpg", dpi=96, facecolor=fig.get_facecolor())
            if number in ORAL_SLIDES:
                # The shorter deck uses its own pagination.
                for element in page:
                    element.remove()
                footer(fig, sorted(ORAL_SLIDES).index(number) + 1, len(ORAL_SLIDES), dark=number == 1)
                oral.savefig(fig, facecolor=fig.get_facecolor())
            plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--output", type=Path, default=PRESENTATION)
    parser.add_argument("--frames", type=Path)
    args = parser.parse_args()
    build(args.results, args.output, args.frames)
