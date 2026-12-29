"""Query cell_counts.db for Parts 2-4. Run as a script to write the results to outputs/."""

import sqlite3

import pandas as pd
from scipy.stats import false_discovery_control, mannwhitneyu

from load_data import DB_PATH, POPULATIONS, ROOT

OUTPUT_DIR = ROOT / "outputs"
ALPHA = 0.05

PATIENT_MEAN = "Patient mean over days 0, 7 and 14"
ALL_SAMPLES = "All samples pooled"
VIEWS = {PATIENT_MEAN: None, "Day 0": 0, "Day 7": 7, "Day 14": 14, ALL_SAMPLES: None}


def query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def frequency_table():
    """Part 2: relative frequency of each population in each sample."""
    return query("SELECT * FROM cell_frequencies ORDER BY sample, population")


def responder_frequencies():
    """Part 3: frequencies in PBMC samples from melanoma patients given miraclib."""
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
    """Two-sided Mann-Whitney U test per population, Benjamini-Hochberg adjusted."""
    rows = []
    for population in POPULATIONS:
        values = observations[observations["population"] == population]
        yes = values.loc[values["response"] == "yes", "percentage"]
        no = values.loc[values["response"] == "no", "percentage"]
        test = mannwhitneyu(yes, no, alternative="two-sided")
        rows.append(
            {
                "population": population,
                "n_responders": len(yes),
                "n_non_responders": len(no),
                "median_responders": yes.median(),
                "median_non_responders": no.median(),
                "median_difference": yes.median() - no.median(),
                "auc": test.statistic / (len(yes) * len(no)),
                "p_value": test.pvalue,
            }
        )
    result = pd.DataFrame(rows)
    result["q_value"] = false_discovery_control(result["p_value"], method="bh")
    result["significant"] = result["q_value"] < ALPHA
    return result


def subset_samples(condition="melanoma", treatment="miraclib", sample_type="PBMC", day=0):
    """Part 4: samples matching the filters. The defaults are the subset Bob asked for."""
    return query(
        """
        SELECT sa.sample_id AS sample, su.subject_id AS subject, su.project_id AS project,
               su.condition, su.treatment, su.response, su.sex, su.age,
               sa.sample_type, sa.time_from_treatment_start
        FROM samples sa
        JOIN subjects su ON su.subject_id = sa.subject_id
        WHERE su.condition = ? AND su.treatment = ?
          AND sa.sample_type = ? AND sa.time_from_treatment_start = ?
        ORDER BY sa.sample_id
        """,
        (condition, treatment, sample_type, day),
    )


def subset_summary(subset):
    """Part 4: samples per project, and subjects per response and sex."""
    parts = [
        ("samples", "project", subset.groupby("project")["sample"].nunique()),
        ("subjects", "response", subset.groupby("response")["subject"].nunique()),
        ("subjects", "sex", subset.groupby("sex")["subject"].nunique()),
    ]
    return pd.DataFrame(
        [
            {"counted": counted, "grouped_by": column, "group": group, "n": n}
            for counted, column, counts in parts
            for group, n in counts.items()
        ]
    )


def mean_b_cells():
    """Part 4: mean B cell count at day 0 in male melanoma responders, over every
    treatment and sample type."""
    return query(
        """
        SELECT AVG(c.count) AS mean_b_cells
        FROM cell_counts c
        JOIN samples sa ON sa.sample_id = c.sample_id
        JOIN subjects su ON su.subject_id = sa.subject_id
        WHERE su.condition = 'melanoma' AND su.sex = 'M' AND su.response = 'yes'
          AND sa.time_from_treatment_start = 0 AND c.population = 'b_cell'
        """
    )["mean_b_cells"].iloc[0]


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    frequency_table().to_csv(OUTPUT_DIR / "frequency_table.csv", index=False)

    frequencies = responder_frequencies()
    select_view(frequencies, PATIENT_MEAN).to_csv(
        OUTPUT_DIR / "responder_boxplot.csv", index=False
    )
    statistics = pd.concat(
        [compare_responders(select_view(frequencies, v)).assign(view=v) for v in VIEWS]
    )
    statistics.to_csv(OUTPUT_DIR / "responder_statistics.csv", index=False)

    subset = subset_samples()
    subset.to_csv(OUTPUT_DIR / "baseline_samples.csv", index=False)
    summary = subset_summary(subset)
    summary.to_csv(OUTPUT_DIR / "baseline_summary.csv", index=False)
    answer = f"{mean_b_cells():.2f}"
    (OUTPUT_DIR / "mean_b_cells.txt").write_text(answer + "\n")

    columns = ["view", "population", "median_difference", "auc", "p_value", "q_value", "significant"]
    print(statistics[columns].round(4).to_string(index=False))
    print(f"\nBaseline samples: {len(subset)}\n{summary.to_string(index=False)}")
    print(f"\nMean B cells, male melanoma responders, day 0: {answer}")


if __name__ == "__main__":
    main()
