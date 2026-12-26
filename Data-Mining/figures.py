"""Draw reproducible, publication-ready figures from the analysis tables."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter, PercentFormatter
import pandas as pd

from analyze import HOURS, METHODS, ROOT


INK = "#17273A"
MUTED = "#4D6072"
GRID = "#DCE4EA"
PAPER = "#F7F9FA"
TEAL = "#087E78"
BLUE = "#345CB3"
RUST = "#B44326"
METHOD_COLORS = dict(zip(METHODS, [BLUE, TEAL, RUST, MUTED]))
CLUSTER_COLORS = [TEAL, RUST]

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": MUTED,
        "axes.edgecolor": GRID,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    }
)


def style_axis(ax, xlabel, ylabel):
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.set_axisbelow(True)
    ax.grid(axis="y")
    ax.tick_params(length=0, pad=6)
    ax.patch.set_alpha(0)


def legend(ax, columns=3):
    ax.legend(
        loc="lower left", bbox_to_anchor=(-0.02, 1.03), ncols=columns, frameon=False,
        handlelength=1.5, columnspacing=1.05, fontsize=9.2, borderaxespad=0,
    )


def read_table(results, name):
    return pd.read_csv(results / f"{name}.csv", index_col=0)


def hourly(ax, results):
    shares = read_table(results, "hourly_shares")
    for method in METHODS[:3]:
        ax.plot(shares.index, 100 * shares[method], lw=2.15, color=METHOD_COLORS[method], label=method)
    style_axis(ax, "Hour of day", "Share within method")
    ax.set(xlim=(0, 23), ylim=(0, 30), xticks=range(0, 24, 3), yticks=range(0, 31, 10))
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    legend(ax)


def weekday(ax, results):
    means = read_table(results, "weekday_mean_per_date")
    positions = range(len(means))
    for offset, method in zip([-0.25, 0, 0.25], METHODS[:3]):
        ax.bar(
            [x + offset for x in positions], means[method], width=0.23,
            color=METHOD_COLORS[method], label=method,
        )
    style_axis(ax, "", "Mean records per date")
    ax.set(xticks=positions, xticklabels=means.index, ylim=(0, 180), yticks=range(0, 181, 40))
    legend(ax)


def monthly(ax, results):
    counts = read_table(results, "monthly_counts")
    dates = pd.to_datetime(counts.index)
    mean_counts = counts[METHODS].sum(axis=1) / counts["calendar_dates"]
    boundary = pd.Timestamp("2026-01-01")
    ax.axvspan(boundary, dates[-1] + pd.Timedelta(days=13), color="#DDEDEB", linewidth=0)
    ax.plot(dates, mean_counts, color=BLUE, lw=2.5)
    ax.scatter(dates, mean_counts, color=BLUE, s=16, zorder=3)
    ax.annotate(
        "Jun 1–12", xy=(dates[-1], mean_counts.iloc[-1]), xytext=(-5, 20),
        textcoords="offset points", ha="right", color=MUTED, fontsize=10,
        arrowprops={"arrowstyle": "-", "color": MUTED},
    )
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    style_axis(ax, "", "Mean records per observed date")
    ax.set(xlim=(dates[0] - pd.Timedelta(days=12), dates[-1] + pd.Timedelta(days=13)), ylim=(0, 480))


def selection(ax, results):
    scores = read_table(results, "model_selection")
    ax.plot(scores.index, scores["silhouette"], color=BLUE, lw=2, marker="o", label="Silhouette")
    ax.plot(
        scores.index, scores["stability_ari_mean"], color=TEAL, lw=2, marker="s",
        label="Mean stability ARI",
    )
    ax.errorbar(
        scores.index, scores["stability_ari_mean"], yerr=scores["stability_ari_sd"],
        ls="none", color=TEAL, capsize=3, alpha=0.7,
    )
    ax.axvspan(1.8, 2.2, color="#E5EBFA", linewidth=0, zorder=0)
    style_axis(ax, "Number of clusters", "Score")
    ax.set(xlim=(1.75, 8.2), ylim=(0, 1.1), xticks=scores.index, yticks=[0, .25, .5, .75, 1])
    legend(ax, columns=2)


def centroids(ax, results):
    centers = read_table(results, "cluster_centroids")
    for cluster, color, label in zip(centers.index, CLUSTER_COLORS, ["Daytime", "Evening-weighted"]):
        ax.plot(HOURS, 100 * centers.loc[cluster], lw=2.65, color=color, label=label)
    style_axis(ax, "Hour of day", "Mean share per profile")
    ax.set(xlim=(0, 23), ylim=(0, 26), xticks=range(0, 24, 3), yticks=[0, 5, 10, 15, 20, 25])
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    legend(ax, columns=2)


def fixed_cctv(ax, results):
    memberships = read_table(results, "cluster_day_types").reset_index()
    fixed = memberships.loc[memberships["method"].eq("Fixed CCTV")].set_index(["period", "day_type"])
    keys = [("2024–2025", "Weekday"), ("2024–2025", "Weekend"), ("2026", "Weekday"), ("2026", "Weekend")]
    rows = fixed.loc[keys, ["1", "2"]]
    totals = rows.sum(axis=1)
    fractions = rows.div(totals, axis=0)
    left = pd.Series(0.0, index=rows.index)
    for cluster, color, label in zip(["1", "2"], CLUSTER_COLORS, ["Daytime", "Evening-weighted"]):
        values = 100 * fractions[cluster]
        ax.barh(range(len(rows)), values, height=.55, left=left, color=color, label=label)
        for y, (part, start) in enumerate(zip(values, left)):
            if part >= 12:
                ax.text(start + part / 2, y, f"{part:.0f}%", va="center", ha="center",
                        color="white", fontsize=11, weight="bold")
        left += values
    tags = [f"{period}  {kind}s  ·  n={total}" for (period, kind), total in totals.items()]
    ax.set(
        xlim=(0, 100), ylim=(3.5, -.5), xticks=[0, 25, 50, 75, 100],
        yticks=range(len(rows)), yticklabels=tags, xlabel="Share of eligible fixed-CCTV profiles",
    )
    ax.spines["left"].set_visible(False)
    ax.patch.set_alpha(0)
    ax.xaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.tick_params(length=0, pad=8)
    legend(ax, columns=2)


def loss(ax, results):
    scores = read_table(results, "evaluation")
    columns = ["global_mean_loss", "method_mean_loss", "kmeans_loss"]
    for offset, period, color, label in [
        (-0.17, "development", BLUE, "2024–2025"),
        (0.17, "holdout", TEAL, "2026 holdout"),
    ]:
        positions = [x + offset for x in range(len(columns))]
        ax.bar(positions, scores.loc[period, columns], width=0.30, color=color, label=label)
    style_axis(ax, "", "Mean squared distance")
    ax.yaxis.set_major_formatter(FormatStrFormatter("%.02f"))
    ax.set(
        ylim=(0, .1), yticks=[0, .02, .04, .06, .08, .1], xticks=range(len(columns)),
        xticklabels=["Global mean", "Method mean", "K-means"],
    )
    legend(ax, columns=2)


FIGURES = {
    "hourly": hourly,
    "weekday": weekday,
    "monthly": monthly,
    "selection": selection,
    "centroids": centroids,
    "fixed_cctv": fixed_cctv,
    "loss": loss,
}


def export(results, output):
    output.mkdir(parents=True, exist_ok=True)
    for name, draw in FIGURES.items():
        fig, ax = plt.subplots(figsize=(8.2, 4.4), layout="constrained")
        draw(ax, results)
        for suffix in ("pdf", "png"):
            fig.savefig(output / f"{name}.{suffix}", dpi=180, facecolor="white")
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "figures")
    options = parser.parse_args()
    export(options.results, options.output)
