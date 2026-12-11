# Statistical analysis and visualization of B92 and E91
# QKD simulation results.

from pathlib import Path
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


# 1. Load experiment data

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "results"
OUTPUT = BASE / "graphs"

OUTPUT.mkdir(exist_ok=True)

normal_files = [
    "raw_results_20261129_212731.csv",
    "raw_results_20261129_214449.csv",
    "raw_results_20261129_222436.csv",
    "raw_results_20261130_001449.csv"
]

normal = pd.concat(
    [pd.read_csv(RESULTS / f) for f in normal_files],
    ignore_index=True
)

eve = pd.read_csv(
    RESULTS / "eve_results_20261130_190947.csv"
)

eve["eve_percent"] = eve["eve_probability"] * 100


# 2. Validate experiment data

assert len(normal) == 240, "Normal row count mismatch"
assert len(eve) == 360, "Eve row count mismatch"

normal_groups = normal.groupby(
    ["protocol", "transmissions"]
)

eve_groups = eve.groupby(
    ["protocol", "eve_percent"]
)

assert len(normal_groups) == 8
assert len(eve_groups) == 12

assert normal_groups.size().eq(30).all()
assert eve_groups.size().eq(30).all()

assert not normal.duplicated(
    ["protocol", "transmissions", "run"]
).any()

assert not eve.duplicated(
    ["protocol", "eve_percent", "run"]
).any()

print("Normal measurements:", len(normal))
print("Eve measurements:", len(eve))
print("Total measurements:", len(normal) + len(eve))


# 3. Plot settings

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 13,
    "legend.fontsize": 10,
    "figure.figsize": (8, 5),
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False
})

styles = {
    "B92": {
        "color": "#1565C0",
        "marker": "o",
        "linestyle": "-"
    },
    "E91": {
        "color": "#D84315",
        "marker": "s",
        "linestyle": "--"
    }
}


def save_plot(fig, filename):
    fig.tight_layout()

    fig.savefig(
        OUTPUT / (filename + ".png"),
        dpi=300,
        bbox_inches="tight"
    )

    fig.savefig(
        OUTPUT / (filename + ".pdf"),
        bbox_inches="tight"
    )

    plt.close(fig)
    print("Saved:", filename)


# 4. Mean and sample standard deviation

def compare_plot(data, x, metric, xlabel,
                 ylabel, filename,
                 log_x=False, ylim=None):

    fig, ax = plt.subplots()

    for protocol in ["B92", "E91"]:

        subset = data[data["protocol"] == protocol]

        stats = subset.groupby(x)[metric].agg(
            ["mean", "std"]
        ).sort_index()

        ax.errorbar(
            stats.index,
            stats["mean"],
            yerr=stats["std"],
            label=protocol,
            capsize=4,
            linewidth=1.8,
            markersize=6,
            clip_on=False,
            **styles[protocol]
        )

    ticks = sorted(data[x].unique())

    if log_x:
        ax.set_xscale("log")

    if ylim is not None:
        ax.set_ylim(ylim)

    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{v:g}" for v in ticks])

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend()

    save_plot(fig, filename)


# 5. Normal condition graphs

compare_plot(
    normal,
    "transmissions",
    "key_rate",
    "Number of transmission rounds",
    "Sifted key rate (bits/s)",
    "03_key_rate",
    log_x=True
)

compare_plot(
    normal,
    "transmissions",
    "qber",
    "Number of transmission rounds",
    "QBER (%)",
    "05_normal_qber",
    log_x=True,
    ylim=(0, 1)
)


# 6. Intercept-and-Resend graphs

compare_plot(
    eve,
    "eve_percent",
    "key_rate",
    "Interception probability (%)",
    "Sifted key rate (bits/s)",
    "07_eve_key_rate"
)

compare_plot(
    eve,
    "eve_percent",
    "qber",
    "Interception probability (%)",
    "QBER (%)",
    "06_eve_qber",
    ylim=(0, 40)
)

compare_plot(
    eve,
    "eve_percent",
    "detection_m20",
    "Interception probability (%)",
    "Detection probability (%)",
    "08_detection_probability_m20",
    ylim=(0, 105)
)


# 7. E91 CHSH parameter

e91 = eve[eve["protocol"] == "E91"]

chsh = e91.groupby("eve_percent")["chsh"].agg(
    ["mean", "std"]
).sort_index()

fig, ax = plt.subplots()

ax.errorbar(
    chsh.index,
    chsh["mean"],
    yerr=chsh["std"],
    color="#1565C0",
    marker="o",
    capsize=4,
    linewidth=1.8,
    label="Simulation"
)

# Classical CHSH bound

ax.axhline(
    2,
    color="black",
    linestyle=":",
    label="Classical bound (S=2)"
)

ax.set_xlabel("Interception probability (%)")
ax.set_ylabel("CHSH parameter (S)")
ax.set_xticks([0, 10, 25, 50, 75, 100])
ax.legend()

save_plot(fig, "09_chsh")


# 8. Export statistical summaries

normal_metrics = [
    "key_length",
    "errors",
    "qber",
    "sifting_efficiency",
    "execution_time",
    "key_rate"
]

eve_metrics = normal_metrics + [
    "intercepted",
    "detection_m20",
    "chsh"
]


def save_summary(data, group_cols, metrics, filename):

    summary = data.groupby(group_cols)[metrics].agg(
        ["mean", "std", "count"]
    )

    summary.columns = [
        f"{metric}_{stat}"
        for metric, stat in summary.columns
    ]

    summary.reset_index().to_csv(
        OUTPUT / filename,
        index=False,
        float_format="%.6f"
    )

    print("\n", filename)
    print(summary.round(4).to_string())


save_summary(
    normal,
    ["protocol", "transmissions"],
    normal_metrics,
    "normal_summary.csv"
)

save_summary(
    eve,
    ["protocol", "eve_percent"],
    eve_metrics,
    "eve_summary.csv"
)

print("\nAll graphs completed successfully.")
print("Output folder:", OUTPUT)
