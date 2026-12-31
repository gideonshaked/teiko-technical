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

PATIENT_MEAN = "Patient mean over days 0, 7 and 14"
ALL_SAMPLES = "All samples pooled"
VIEWS = {PATIENT_MEAN: None, "Day 0": 0, "Day 7": 7, "Day 14": 14, ALL_SAMPLES: None}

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


def select_view(frequencies, view):
    """Reduce responder_frequencies() to the observations that one of VIEWS compares."""
    if view == PATIENT_MEAN:
        return frequencies.groupby(["subject", "response", "population"], as_index=False)[
            "percentage"
        ].mean()
    if view == ALL_SAMPLES:
        return frequencies
    return frequencies[frequencies["day"] == VIEWS[view]]


def compare_responders(observations):
    """Two-sided Mann-Whitney U test per population, Benjamini-Hochberg adjusted.

    Predicting response depends on whether responders tend to rank above or below
    non-responders, which is what this test measures. It also does not assume that
    frequencies are normally distributed.
    """
    rows = []
    for population in POPULATIONS:
        values = observations[observations["population"] == population]
        yes = values.loc[values["response"] == "yes", "percentage"]
        no = values.loc[values["response"] == "no", "percentage"]
        test = mannwhitneyu(yes, no, alternative="two-sided")
        rows.append(
            {
                "population": population,
                "median_responders": yes.median(),
                "median_non_responders": no.median(),
                "mann_whitney_u": test.statistic,
                "p_value": test.pvalue,
            }
        )
    result = pd.DataFrame(rows)
    result["q_value"] = false_discovery_control(result["p_value"], method="bh")
    result["significant"] = result["q_value"] < ALPHA
    return result


def draw_boxplot(observations):
    data = observations.assign(group=observations["response"].map(RESPONSE_LABELS))
    plt.rcParams.update({"figure.dpi": 300, "savefig.dpi": 300})
    fig, ax = plt.subplots(figsize=(7, 3.6))
    sns.boxplot(
        data=data, x="population", y="percentage", hue="group",
        order=POPULATIONS, hue_order=list(COLORS), palette=COLORS,
        width=0.65, gap=0.12, linewidth=0.8, fliersize=1.5, ax=ax,
    )
    ax.set_xticks(range(len(POPULATIONS)), [LABELS[p] for p in POPULATIONS])
    ax.set(
        title="Immune cell frequencies in melanoma patients given miraclib (PBMC samples)",
        xlabel="",
        ylabel="Relative frequency (%)",
    )
    ax.set_ylim(bottom=0)
    sns.despine(ax=ax)
    sns.move_legend(ax, "upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False,
                    title="Patient group")
    fig.savefig(BOXPLOT_PATH, bbox_inches="tight", facecolor="white")


def main():
    observations = select_view(responder_frequencies(), PATIENT_MEAN)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    draw_boxplot(observations)
    patients = observations.groupby("response")["subject"].nunique()
    print(
        f"Part 3: {patients['yes']} responders and {patients['no']} non-responders "
        "(melanoma, miraclib, PBMC)"
    )
    statistics = compare_responders(observations)
    statistics.to_csv(STATISTICS_PATH, index=False)
    print(statistics.round(3).to_string(index=False))
    print(f"Table: {STATISTICS_PATH.relative_to(ROOT)}")
    print(f"Boxplot: {BOXPLOT_PATH.relative_to(ROOT)}\n")


if __name__ == "__main__":
    main()
