"""Part 3: compare population frequencies between miraclib responders and non-responders."""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import statsmodels.formula.api as smf
from scipy.stats import false_discovery_control

from load_data import POPULATIONS, ROOT
from src.database import query

OUTPUT_DIR = ROOT / "outputs" / "part3"
BOXPLOT_PATH = OUTPUT_DIR / "responder_boxplot.png"
STATISTICS_PATH = OUTPUT_DIR / "responder_statistics.csv"

ALPHA = 0.05

DAYS = [0, 7, 14]
MODEL = "percentage ~ C(response) * C(day) + age + sex + project"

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
        SELECT su.subject_id AS subject, su.response, su.age, su.sex, su.project_id AS project,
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
    """Linear mixed model per population, with a random intercept for each patient.

    The model uses all three samples from a patient without treating them as
    independent, lets the difference between the groups change from day to day, and
    adjusts it for age, sex and project. A Wald test asks whether they differ on any day.
    P-values are Benjamini-Hochberg adjusted over the populations.
    """
    response = "C(response)[T.yes]"
    changes = [f"{response}:C(day)[T.{day}]" for day in DAYS[1:]]
    rows = []
    for population in POPULATIONS:
        data = frequencies[frequencies["population"] == population]
        with warnings.catch_warnings():
            # statsmodels warns when the variance between patients is estimated as zero,
            # which is a valid fit: samples from one patient are then no more alike than
            # samples from different patients.
            warnings.simplefilter("ignore")
            fit = smf.mixedlm(MODEL, data, groups=data["subject"]).fit()
        test = fit.wald_test(", ".join(f"{term} = 0" for term in [response, *changes]), scalar=True)
        differences = [fit.params[response], *(fit.params[response] + fit.params[changes])]
        rows.append(
            {
                "population": population,
                **{f"difference_day_{day}": value for day, value in zip(DAYS, differences)},
                "wald_chi2": float(test.statistic),
                "p_value": float(test.pvalue),
            }
        )
    statistics = pd.DataFrame(rows)
    statistics["q_value"] = false_discovery_control(statistics["p_value"], method="bh")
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
