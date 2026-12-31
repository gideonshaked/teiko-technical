"""Read cell_counts.db."""

import sqlite3

import pandas as pd

from load_data import DB_PATH


def query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
