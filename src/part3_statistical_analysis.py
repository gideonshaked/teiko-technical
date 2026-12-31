"""Part 3: compare population frequencies between miraclib responders and non-responders."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy.stats import false_discovery_control, ttest_ind

from load_data import POPULATIONS, ROOT
from src.database import query

OUTPUT_DIR = ROOT / "outputs" / "part3"
BOXPLOT_PATH = OUTPUT_DIR / "responder_boxplot.png"
STATISTICS_PATH = OUTPUT_DIR / "responder_statistics.csv"

ALPHA = 0.05
DAYS = [0, 7, 14]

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
        SELECT su.subject_id AS subject, su.response,
               sa.time_from_treatment_start AS day, f.sample, f.population, f.percentage
        FROM cell_frequencies f
        JOIN samples sa ON sa.sample_id = f.sample
        JOIN subjects su ON su.subject_id = sa.subject_id
        WHERE su.condition = 'melanoma' AND su.treatment = 'miraclib'
          AND sa.sample_type = 'PBMC' AND su.response IS NOT NULL
        ORDER BY f.sample, f.population
        """
    )


def compare_responders(frequencies):
    """Two-sided Welch's t-test per population on each day, with within-day BH adjustment.

    Each patient appears once per day, so observations within a day are independent.
    P-values are Benjamini-Hochberg adjusted across the five populations within each day.
    """
    rows = []
    for day in DAYS:
        day_data = frequencies[frequencies["day"] == day]
        day_rows = []
        for population in POPULATIONS:
            pop_data = day_data[day_data["population"] == population]
            responders = pop_data.loc[pop_data["response"] == "yes", "percentage"]
            non_responders = pop_data.loc[pop_data["response"] == "no", "percentage"]
            result = ttest_ind(responders, non_responders, equal_var=False)
            ci = result.confidence_interval(confidence_level=0.95)
            day_rows.append(
                {
                    "day": day,
                    "population": population,
                    "responder_mean": float(responders.mean()),
                    "non_responder_mean": float(non_responders.mean()),
                    "difference": float(responders.mean() - non_responders.mean()),
                    "ci_low": float(ci.low),
                    "ci_high": float(ci.high),
                    "t_statistic": float(result.statistic),
                    "p_value": float(result.pvalue),
                }
            )
        adjusted = false_discovery_control([r["p_value"] for r in day_rows], method="bh")
        for row, adjusted_p in zip(day_rows, adjusted):
            row["adjusted_p_value"] = float(adjusted_p)
            row["significant"] = bool(adjusted_p < ALPHA)
            rows.append(row)
    return pd.DataFrame(rows)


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
    print(statistics.round(4).to_string(index=False))
    print(f"Table: {STATISTICS_PATH.relative_to(ROOT)}")
    print(f"Boxplot: {BOXPLOT_PATH.relative_to(ROOT)}\n")


if __name__ == "__main__":
    main()
