"""Write the results that the dashboard page in docs/ displays: data.json and the boxplot."""

import json
import shutil

from load_data import POPULATIONS, ROOT
from src import part2_initial_analysis as part2
from src import part3_statistical_analysis as part3
from src import part4_data_subset_analysis as part4
from src.database import query

DATA_PATH = ROOT / "docs" / "data.json"


def frequency_data():
    """One [sample, total, count and percentage per population...] row per sample."""
    table = part2.frequency_table()
    counts = table.pivot(index="sample", columns="population", values="count")
    percentages = table.pivot(index="sample", columns="population", values="percentage").round(2)
    totals = table.groupby("sample")["total_count"].first()
    return [
        [sample, int(totals[sample]), *count, *percentage]
        for sample, count, percentage in zip(
            counts.index, counts[POPULATIONS].values.tolist(), percentages[POPULATIONS].values.tolist()
        )
    ]


def responder_data():
    """Number of patients in each group and the results of the tests."""
    frequencies = part3.responder_frequencies()
    return {
        "patients": frequencies.groupby("response")["subject"].nunique().to_dict(),
        "statistics": part3.compare_responders(frequencies).to_dict("records"),
    }


def subset_data():
    """Samples and counts for every combination of the Part 4 filters that has samples."""
    combinations = query(
        """
        SELECT DISTINCT su.condition, su.treatment, sa.sample_type, sa.time_from_treatment_start
        FROM samples sa
        JOIN subjects su ON su.subject_id = sa.subject_id
        ORDER BY 1, 2, 3, 4
        """
    )
    subsets = []
    for filters in combinations.values.tolist():
        samples = part4.subset_samples(*filters)
        subsets.append(
            {
                "filters": filters,
                "counts": {
                    name: part4.count_by(samples, group, counted).values.tolist()
                    for name, group, counted in part4.COUNTS
                },
                "samples": samples[["sample", "subject", "project", "response", "sex", "age"]]
                .fillna("")
                .values.tolist(),
            }
        )
    return subsets


def main():
    data = {
        "populations": [[p, part3.LABELS[p]] for p in POPULATIONS],
        "frequencies": frequency_data(),
        "responders": responder_data(),
        "subsets": subset_data(),
        "mean_b_cells": f"{part4.mean_b_cells():.2f}",
    }
    DATA_PATH.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
    shutil.copy(part3.BOXPLOT_PATH, DATA_PATH.parent)
    print(f"Dashboard data: {DATA_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
