"""Create cell_counts.db from cell-count.csv."""

import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "cell-count.csv"
SCHEMA_PATH = ROOT / "schema.sql"
DB_PATH = ROOT / "cell_counts.db"

POPULATIONS = ["b_cell", "cd8_t_cell", "cd4_t_cell", "nk_cell", "monocyte"]


def main():
    with CSV_PATH.open(newline="") as f:
        rows = list(csv.DictReader(f))

    # A set collapses each subject's repeated rows. If a subject's attributes
    # ever disagreed between rows, the primary key would reject the load.
    subjects = {
        (
            r["subject"],
            r["project"],
            r["condition"],
            int(r["age"]),
            r["sex"],
            r["treatment"],
            r["response"] or None,
        )
        for r in rows
    }
    samples = [
        (r["sample"], r["subject"], r["sample_type"], int(r["time_from_treatment_start"]))
        for r in rows
    ]
    counts = [(r["sample"], p, int(r[p])) for r in rows for p in POPULATIONS]

    DB_PATH.unlink(missing_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text())
    with conn:
        conn.executemany("INSERT INTO subjects VALUES (?, ?, ?, ?, ?, ?, ?)", subjects)
        conn.executemany("INSERT INTO samples VALUES (?, ?, ?, ?)", samples)
        conn.executemany("INSERT INTO cell_counts VALUES (?, ?, ?)", counts)
    conn.close()

    print(f"{DB_PATH.name}: {len(subjects)} subjects, {len(samples)} samples, {len(counts)} counts")


if __name__ == "__main__":
    main()
