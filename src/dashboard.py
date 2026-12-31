"""Write docs/data.json, the results that the dashboard page in docs/ displays."""

import json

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
    """Boxplot values and test results for each of part3.VIEWS."""
    frequencies = part3.responder_frequencies()
    views = {}
    for view in part3.VIEWS:
        observations = part3.select_view(frequencies, view)
        views[view] = {
            "values": {
                label: {
                    population: observations.loc[
                        (observations["response"] == response)
                        & (observations["population"] == population),
                        "percentage",
                    ]
                    .round(3)
                    .tolist()
                    for population in POPULATIONS
                }
                for response, label in part3.RESPONSE_LABELS.items()
            },
            "statistics": part3.compare_responders(observations).to_dict("records"),
        }
    return views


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
        "colors": part3.COLORS,
        "title": part3.TITLE,
        "frequencies": frequency_data(),
        "responders": responder_data(),
        "subsets": subset_data(),
        "mean_b_cells": f"{part4.mean_b_cells():.2f}",
    }
    DATA_PATH.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
    print(f"Dashboard data: {DATA_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
