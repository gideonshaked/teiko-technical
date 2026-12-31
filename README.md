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

**No population differs significantly between responders and non-responders after correction for multiple testing.**
The comparison covers 331 responders and 325 non-responders, all melanoma patients given miraclib, using PBMC samples only.
The gaps are responders minus non-responders, in percentage points of all cells.

| Population | Gap on day 0 | Gap on day 7 | Gap on day 14 | Wald chi-squared | p | q |
|---|---|---|---|---|---|---|
| B cell | +0.28 | -0.39 | -0.57 | 8.93 | 0.030 | 0.076 |
| CD8 T cell | -0.19 | -0.11 | +0.10 | 0.41 | 0.938 | 0.938 |
| CD4 T cell | +0.16 | +1.05 | +0.75 | 10.96 | 0.012 | 0.060 |
| NK cell | +0.06 | -0.42 | -0.30 | 2.85 | 0.416 | 0.693 |
| Monocyte | -0.32 | -0.13 | +0.03 | 1.05 | 0.789 | 0.938 |

CD4 T cells come closest (q = 0.060), followed by B cells (q = 0.076).
After treatment starts, responders have slightly more CD4 T cells and slightly fewer B cells, but every gap is about one percentage point or less and the groups overlap almost completely in the boxplot.
Neither population could pick out responders on its own, and both are hypotheses to test in another cohort.

Method:

- Each population gets a linear mixed model, `percentage ~ response * day + age + sex + project`, with a random intercept for each patient. The random intercept accounts for each patient giving three samples, and `response * day` lets the gap between the groups change over time.
- A Wald test with three degrees of freedom asks whether there is a gap on any of the three days, which gives one p-value per population.
- The q-values are Benjamini-Hochberg adjusted over the five populations, and the threshold is q < 0.05.
- The estimated variance between patients is zero for every population, because samples from one patient are no more alike than samples from different patients.
- Two-sided Mann-Whitney U tests on day 0 and on day 14, which do not assume normal data, also find no significant difference. The pipeline does not run them.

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
| `src/part3_statistical_analysis.py` | fits the mixed models and draws the boxplot |
| `src/part4_data_subset_analysis.py` | selects and counts the baseline samples, and averages B cells |
| `src/dashboard.py` | writes the results from the database to `docs/data.json` and copies the boxplot beside it |
| `docs/` | the dashboard page, which displays both and is hosted on GitHub Pages |

The dashboard calls the same functions as the pipeline, so the two cannot report different numbers.
The filtering happens in SQL, and pandas and SciPy handle the statistics.
