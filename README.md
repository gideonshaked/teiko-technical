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

**No population differs significantly between responders and non-responders, before treatment (day 0) or after two weeks of it (day 14).**
The comparison covers 331 responders and 325 non-responders, all melanoma patients given miraclib, using PBMC samples only.

| Day | Population | Median, responders (%) | Median, non-responders (%) | Mann-Whitney U | p | q |
|---|---|---|---|---|---|---|
| 0 | B cell | 9.79 | 9.76 | 55244 | 0.549 | 0.885 |
| 0 | CD8 T cell | 24.40 | 24.60 | 52203 | 0.514 | 0.885 |
| 0 | CD4 T cell | 29.63 | 29.53 | 54414 | 0.796 | 0.885 |
| 0 | NK cell | 15.00 | 14.89 | 53437 | 0.885 | 0.885 |
| 0 | Monocyte | 19.61 | 20.29 | 50754 | 0.211 | 0.885 |
| 14 | B cell | 9.11 | 9.84 | 47849 | 0.014 | 0.072 |
| 14 | CD8 T cell | 25.08 | 24.56 | 54591 | 0.741 | 0.741 |
| 14 | CD4 T cell | 30.79 | 30.07 | 58102 | 0.075 | 0.189 |
| 14 | NK cell | 14.35 | 14.65 | 51347 | 0.315 | 0.525 |
| 14 | Monocyte | 19.62 | 19.75 | 52676 | 0.647 | 0.741 |

Day 0 shows whether cell frequencies could predict response before a patient takes the drug.
They could not: every q is 0.885.
Day 14 shows whether the groups differ once the drug has had time to act.
B cells come closest, with a slightly lower frequency in responders (p = 0.014, q = 0.072).

Method:

- Each population gets a two-sided Mann-Whitney U test on each of the two days. It tests whether responders tend to rank above or below non-responders, and it does not assume normal data.
- Each patient has one sample per day, so the observations in a test are independent.
- The q-values are Benjamini-Hochberg adjusted over the five populations within a day, and the threshold is q < 0.05. The two days answer separate questions, so there is no adjustment across them.
- Day 7 appears in the boxplot but is not tested.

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
| `src/dashboard.py` | writes the results from the database to `docs/data.json` and copies the boxplot beside it |
| `docs/` | the dashboard page, which displays both and is hosted on GitHub Pages |

The dashboard calls the same functions as the pipeline, so the two cannot report different numbers.
The filtering happens in SQL, and pandas and SciPy handle the statistics.
