"""Part 4: baseline melanoma PBMC samples from patients given miraclib."""

from load_data import ROOT
from src.database import query

OUTPUT_DIR = ROOT / "outputs" / "part4"

# Name of each count, the column that defines its groups, and what is counted.
COUNTS = [
    ("samples_per_project", "project", "sample"),
    ("subjects_by_response", "response", "subject"),
    ("subjects_by_sex", "sex", "subject"),
]


def subset_samples(condition="melanoma", treatment="miraclib", sample_type="PBMC", day=0):
    """Samples matching the filters. The defaults are the subset Bob asked for."""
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


def count_by(subset, group, counted):
    """Number of distinct samples or subjects in each group of a subset."""
    return subset.groupby(group)[counted].nunique().rename(f"n_{counted}s").reset_index()


def mean_b_cells():
    """Mean B cell count at day 0 in male melanoma responders, over every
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
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    subset = subset_samples()
    subset.to_csv(OUTPUT_DIR / "melanoma_miraclib_pbmc_baseline_samples.csv", index=False)
    print(f"Part 4: {len(subset)} baseline PBMC samples from melanoma patients given miraclib")
    for name, group, counted in COUNTS:
        counts = count_by(subset, group, counted)
        counts.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
        print(f"\n{counts.to_string(index=False)}")
    print(f"\nMean B cells, male melanoma responders, day 0: {mean_b_cells():.2f}")
    print(f"Tables: {OUTPUT_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
