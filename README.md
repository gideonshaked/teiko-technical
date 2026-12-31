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

It shows the results of Parts 2 to 4, with filters for each.
`make dashboard` serves the same page at <http://localhost:8501>.
In Codespaces, open port 8501 from the Ports tab.

## Results

### Part 2: frequency of each cell type

`make pipeline` writes the table to `outputs/part2/frequency_table.csv`.
It holds 52,500 rows, one for each of the five populations in each of the 10,500 samples.

### Part 3: responders and non-responders

**No population differs significantly between responders and non-responders after correction for multiple testing.**
The comparison covers 331 responders and 325 non-responders, all melanoma patients given miraclib, using PBMC samples only.

| Population | Median, responders (%) | Median, non-responders (%) | Mann-Whitney U | p | q |
|---|---|---|---|---|---|
| B cell | 9.67 | 9.84 | 51499 | 0.346 | 0.432 |
| CD8 T cell | 24.90 | 25.01 | 52591 | 0.622 | 0.622 |
| CD4 T cell | 30.21 | 29.82 | 59855 | 0.012 | 0.062 |
| NK cell | 14.74 | 14.96 | 50081 | 0.127 | 0.317 |
| Monocyte | 19.79 | 20.28 | 51079 | 0.264 | 0.432 |

CD4 T cells come closest.
Responders have slightly more of them, and the unadjusted p-value is below 0.05, but the adjusted value is not.
The medians are only 0.4 percentage points apart and the groups overlap almost completely in the boxplot, so CD4 T cell frequency alone could not pick out responders.
At day 0, the only timepoint that could guide a treatment decision, no population shows a difference (every q is 0.89).
Bob should treat CD4 T cells as a hypothesis to test in another cohort, not as a predictor.

Method:

- Each patient gave three samples, on days 0, 7 and 14. Samples from one patient are not independent, so the main analysis averages them into one value per patient.
- Each population gets a two-sided Mann-Whitney U test, which does not assume normal data.
- The q-values are Benjamini-Hochberg adjusted over the five populations, and the threshold is q < 0.05.

The same tests on each day separately also find nothing significant.
The dashboard shows those results.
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
| `src/part3_statistical_analysis.py` | runs the statistical tests and draws the boxplot |
| `src/part4_data_subset_analysis.py` | selects and counts the baseline samples, and averages B cells |
| `src/dashboard.py` | writes the results from the database to `docs/data.json` |
| `docs/` | the dashboard page, which displays `data.json` and is hosted on GitHub Pages |

The dashboard calls the same functions as the pipeline, so the two cannot report different numbers.
The filtering happens in SQL, and pandas and SciPy handle the statistics.
