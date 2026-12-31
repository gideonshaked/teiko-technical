# Loblaw Bio Clinical Trial Immune Cell Analysis

Relational database, statistical analysis pipeline, and interactive dashboard for immune cell population profiling in Loblaw Bio's clinical trial.

## Dashboard

- **Live:** <https://gideonshaked.github.io/teiko-technical/>
- **Local:** <http://localhost:8501> via `make dashboard` (in GitHub Codespaces, open port 8501 from the Ports tab)

## Running in GitHub Codespaces (or locally)

Requires Python 3.12+.

```bash
make setup      # create .venv and install dependencies from requirements.txt
make pipeline   # build cell_counts.db, run Parts 2–4, and update dashboard data
make dashboard  # refresh dashboard data and serve docs/ on port 8501
```

To initialize the database directly without Make:

```bash
python load_data.py
```

Override the interpreter with `PYTHON=python3` if needed (e.g., `make setup PYTHON=python3`).

## Outputs

`make pipeline` generates:

| Path | Description |
|---|---|
| `cell_counts.db` | SQLite database (`subjects`, `samples`, `cell_counts`, and `cell_frequencies` view) |
| `outputs/part2/frequency_table.csv` | Relative frequencies across all 10,500 samples (52,500 rows) |
| `outputs/part3/responder_statistics.csv` | Per-day Welch's t-tests with within-day Benjamini-Hochberg adjustment (melanoma, miraclib, PBMC) |
| `outputs/part3/responder_boxplot.png` | Responder vs. non-responder relative frequency boxplots across days 0, 7, and 14 |
| `outputs/part4/` | Baseline melanoma PBMC miraclib subset CSV and project, response, and sex summary counts |
| `docs/data.json`, `docs/responder_boxplot.png` | Static assets backing the dashboard |

Because GitHub Pages serves `docs/` directly without running `make`, re-run `make pipeline` before committing and pushing whenever `cell-count.csv`, `src/schema.sql`, or Python analysis code changes.
