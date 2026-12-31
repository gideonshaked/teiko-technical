# Miraclib trial: immune cell populations

This project loads `cell-count.csv` into SQLite, answers Bob's questions about the trial, and shows the results in an interactive dashboard.

## Running it

In GitHub Codespaces, or any environment with Python 3.12 or later:

```bash
make setup      # install dependencies into .venv
make pipeline   # build cell_counts.db, print the results, save them to outputs/
make dashboard  # serve the dashboard on port 8501
```

Set `PYTHON` if your interpreter has another name, as in `make setup PYTHON=python3`.

## Dashboard

**<https://gideonshaked.github.io/teiko-technical/>**

It shows the results of Parts 2 to 4, with filters for the samples.
`make dashboard` serves the same page at <http://localhost:8501>.
In Codespaces, open port 8501 from the Ports tab.

## Results

### Part 2: frequency of each cell type

`make pipeline` writes the table to `outputs/part2/frequency_table.csv`.
It holds 52,500 rows, one for each of the five populations in each of the 10,500 samples.

### Part 3: responders and non-responders

**No population differs significantly at baseline (day 0); on day 7, CD4 T cells are marginally higher in responders (+1.03 percentage points, within-day adjusted p = 0.0498).**
The comparison covers 331 responders and 325 non-responders on each day (days 0, 7 and 14), all melanoma patients given miraclib, using PBMC samples only.

| Day | Population | Responders | Non-responders | Difference (95% CI) | p-value | Adjusted p-value | Significant |
|---:|---|---:|---:|---|---:|---:|---|
| 0 | B cell | 10.09% | 9.77% | +0.31 pp (-0.18, +0.80) | 0.2115 | 0.8447 | No |
| 0 | CD8 T cell | 24.82% | 25.00% | -0.18 pp (-0.91, +0.54) | 0.6194 | 0.8751 | No |
| 0 | CD4 T cell | 29.98% | 29.83% | +0.14 pp (-0.61, +0.90) | 0.7085 | 0.8751 | No |
| 0 | NK cell | 15.22% | 15.17% | +0.05 pp (-0.55, +0.65) | 0.8751 | 0.8751 | No |
| 0 | Monocyte | 19.90% | 20.22% | -0.32 pp (-0.98, +0.34) | 0.3379 | 0.8447 | No |
| 7 | B cell | 9.75% | 10.11% | -0.36 pp (-0.86, +0.13) | 0.1498 | 0.2710 | No |
| 7 | CD8 T cell | 24.80% | 24.90% | -0.10 pp (-0.80, +0.59) | 0.7720 | 0.7720 | No |
| 7 | CD4 T cell | 30.75% | 29.72% | +1.03 pp (+0.25, +1.81) | 0.0100 | 0.0498 | Yes |
| 7 | NK cell | 14.66% | 15.09% | -0.43 pp (-1.04, +0.17) | 0.1626 | 0.2710 | No |
| 7 | Monocyte | 20.05% | 20.18% | -0.13 pp (-0.78, +0.51) | 0.6852 | 0.7720 | No |
| 14 | B cell | 9.56% | 10.11% | -0.55 pp (-1.04, -0.05) | 0.0310 | 0.1508 | No |
| 14 | CD8 T cell | 25.03% | 24.93% | +0.10 pp (-0.63, +0.83) | 0.7880 | 0.9360 | No |
| 14 | CD4 T cell | 30.89% | 30.16% | +0.73 pp (-0.03, +1.50) | 0.0603 | 0.1508 | No |
| 14 | NK cell | 14.65% | 14.96% | -0.31 pp (-0.93, +0.30) | 0.3129 | 0.5215 | No |
| 14 | Monocyte | 19.87% | 19.85% | +0.03 pp (-0.66, +0.72) | 0.9360 | 0.9360 | No |

At baseline (day 0), no population shows any sign of a difference (all adjusted p >= 0.84), so these frequencies do not predict response before treatment starts.
On day 7, responders average slightly more CD4 T cells (+1.03 pp, adjusted p = 0.0498), and on day 14 they remain modestly higher (+0.73 pp, adjusted p = 0.151) alongside slightly fewer B cells (-0.55 pp, adjusted p = 0.151).
The day 7 CD4 T-cell result is small (~0.2 SD), borderline, and does not survive correction across all 15 tests (adjusted p = 0.150), with the two groups overlapping almost completely in the boxplot.
Neither population could pick out responders on its own, and CD4 T cells are a hypothesis to test in another cohort.

Method:

- Each patient contributes one PBMC sample per timepoint (days 0, 7 and 14), so running one test per day keeps all 656 observations within each test independent.
- Each population on each day is compared with a two-sided Welch's t-test, which compares group means without assuming equal variances and is well-suited to n > 300 per group with mild skewness.
- P-values are Benjamini-Hochberg adjusted across the five populations within each day (threshold 0.05), treating baseline, day 7 and day 14 as separate timepoint comparisons.

`make pipeline` saves the table to `outputs/part3/responder_statistics.csv` and the boxplot to `outputs/part3/responder_boxplot.png`.

### Part 4: baseline subset

The database holds 656 baseline PBMC samples from melanoma patients given miraclib, one per patient.

| Group | Count |
|---|---|
| Samples in prj1 | 384 |
| Samples in prj3 | 272 |
| Responders | 331 |
| Non-responders | 325 |
| Males | 344 |
| Females | 312 |

`make pipeline` saves the list of samples and the three sets of counts to `outputs/part4/`.

Male melanoma responders average **10206.15** B cells at day 0, over all treatments and sample types.

## Database schema

`src/schema.sql` defines three tables and a view.

| Object | One row per | Contents |
|---|---|---|
| `subjects` | patient | project, condition, age, sex, treatment, response |
| `samples` | biological sample | patient, sample type, days from treatment start |
| `cell_counts` | population in a sample | cell count |
| `cell_frequencies` (view) | population in a sample | total count and percentage |

Patient attributes never vary between a patient's samples, so they are stored once in `subjects`, where two samples cannot disagree about them.
`response` is empty for the healthy subjects, who received no treatment.

Populations are rows rather than columns.
A new population in a larger panel needs new rows, not a schema change, and one query computes frequencies for any number of populations.
The view keeps the frequency calculation in one place for the pipeline and the dashboard.

The indexes cover the lookups that Parts 3 and 4 make, by condition and treatment and from patient to sample, so they stay quick as projects and samples are added.
With many more projects, patient IDs might repeat between them, and the `subjects` key would then need to include the project.
A patient who switched drugs would need a separate `treatments` table.
The view recomputes every total when queried, so millions of samples would call for stored totals.
Project details such as site or sponsor would go in a `projects` table keyed on `project_id`.
Many people writing at once would call for a server database such as PostgreSQL, and the schema would carry over with little change.

## Code structure

| File | Role |
|---|---|
| `load_data.py` | builds the database from the CSV, using only the standard library |
| `src/schema.sql` | tables, indexes and view |
| `src/database.py` | runs a query against the database |
| `src/part2_initial_analysis.py` | builds and saves the frequency table |
| `src/part3_statistical_analysis.py` | runs per-day Welch's t-tests and draws the boxplot |
| `src/part4_data_subset_analysis.py` | selects and counts the baseline samples, and averages B cells |
| `src/dashboard.py` | writes the results from the database to `docs/data.json` and copies the boxplot beside it |
| `docs/` | the dashboard page, which displays both and is hosted on GitHub Pages |

The dashboard calls the same functions as the pipeline, so the two cannot report different numbers.
The filtering happens in SQL, and pandas and SciPy handle the statistics.
