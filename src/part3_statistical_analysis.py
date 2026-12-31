"""Part 3: compare population frequencies between miraclib responders and non-responders."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy.stats import false_discovery_control, mannwhitneyu

from load_data import POPULATIONS, ROOT
from src.database import query

OUTPUT_DIR = ROOT / "outputs" / "part3"
BOXPLOT_PATH = OUTPUT_DIR / "responder_boxplot.png"
STATISTICS_PATH = OUTPUT_DIR / "responder_statistics.csv"

ALPHA = 0.05

# Day 0 asks whether frequencies before treatment predict response. Day 14 asks
# whether they differ after treatment. These are separate questions, so p-values
# are adjusted within each day and not across both.
TEST_DAYS = [0, 14]

TITLE = "Immune cell frequencies in melanoma patients given miraclib (PBMC samples)"
LABELS = {
    "b_cell": "B cell",
    "cd8_t_cell": "CD8 T cell",
    "cd4_t_cell": "CD4 T cell",
    "nk_cell": "NK cell",
    "monocyte": "Monocyte",
}
RESPONSE_LABELS = {"yes": "Responder", "no": "Non-responder"}
COLORS = {"Responder": "#0072B2", "Non-responder": "#E69F00"}


def responder_frequencies():
    """Frequencies in PBMC samples from melanoma patients given miraclib."""
    return query(
        """
        SELECT su.subject_id AS subject, su.response, sa.time_from_treatment_start AS day,
               f.sample, f.population, f.percentage
        FROM cell_frequencies f
        JOIN samples sa ON sa.sample_id = f.sample
        JOIN subjects su ON su.subject_id = sa.subject_id
        WHERE su.condition = 'melanoma' AND su.treatment = 'miraclib'
          AND sa.sample_type = 'PBMC' AND su.response IS NOT NULL
        ORDER BY f.sample, f.population
        """
    )


def compare_responders(frequencies):
    """Two-sided Mann-Whitney U test per population on each of TEST_DAYS,
    Benjamini-Hochberg adjusted over the populations within a day.

    Predicting response depends on whether responders tend to rank above or below
    non-responders, which is what this test measures. It also does not assume that
    frequencies are normally distributed.
    """
    results = []
    for day in TEST_DAYS:
        rows = []
        for population in POPULATIONS:
            values = frequencies[
                (frequencies["day"] == day) & (frequencies["population"] == population)
            ]
            yes = values.loc[values["response"] == "yes", "percentage"]
            no = values.loc[values["response"] == "no", "percentage"]
            test = mannwhitneyu(yes, no, alternative="two-sided")
            rows.append(
                {
                    "day": day,
                    "population": population,
                    "median_responders": yes.median(),
                    "median_non_responders": no.median(),
                    "mann_whitney_u": test.statistic,
                    "p_value": test.pvalue,
                }
            )
        result = pd.DataFrame(rows)
        result["q_value"] = false_discovery_control(result["p_value"], method="bh")
        results.append(result)
    statistics = pd.concat(results, ignore_index=True)
    statistics["significant"] = statistics["q_value"] < ALPHA
    return statistics


def draw_boxplot(frequencies):
    data = frequencies.assign(group=frequencies["response"].map(RESPONSE_LABELS))
    plt.rcParams.update({"figure.dpi": 300, "savefig.dpi": 300})
    grid = sns.catplot(
        data=data, kind="box", orient="h", x="percentage", y="day", hue="group", col="population",
        col_order=POPULATIONS, hue_order=list(COLORS), palette=COLORS,
        width=0.7, gap=0.1, linewidth=0.8, fliersize=1.5, height=3.6, aspect=0.6,
    )
    for ax, population in zip(grid.axes.flat, POPULATIONS):
        ax.set_title(LABELS[population])
        ax.tick_params(axis="y", length=0)
    grid.set(xlim=(0, None), xticks=range(0, 51, 20))
    grid.set_axis_labels("", "Days from treatment start")
    grid.figure.supxlabel("Relative frequency (%)", y=0.03, fontsize="medium")
    sns.move_legend(
        grid, "upper center", bbox_to_anchor=(0.5, 0.01), ncol=2, title="Patient group"
    )
    grid.figure.suptitle(TITLE, y=1.04)
    grid.savefig(BOXPLOT_PATH, facecolor="white")


def main():
    frequencies = responder_frequencies()
    statistics = compare_responders(frequencies)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    draw_boxplot(frequencies)
    statistics.to_csv(STATISTICS_PATH, index=False)

    patients = frequencies.groupby("response")["subject"].nunique()
    print(
        f"Part 3: {patients['yes']} responders and {patients['no']} non-responders "
        "(melanoma, miraclib, PBMC)"
    )
    print(statistics.round(3).to_string(index=False))
    print(f"Table: {STATISTICS_PATH.relative_to(ROOT)}")
    print(f"Boxplot: {BOXPLOT_PATH.relative_to(ROOT)}\n")


if __name__ == "__main__":
    main()
