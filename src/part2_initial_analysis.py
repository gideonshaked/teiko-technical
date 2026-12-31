"""Part 2: relative frequency of each cell population in each sample."""

from load_data import ROOT
from src.database import query

OUTPUT_PATH = ROOT / "outputs" / "part2" / "frequency_table.csv"


def frequency_table():
    """Relative frequency of each population in each sample."""
    return query("SELECT * FROM cell_frequencies ORDER BY sample, population")


def main():
    table = frequency_table()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUTPUT_PATH, index=False)
    print("Part 2: relative frequency of each population in each sample")
    print(table.head(10).round(2).to_string(index=False))
    print(f"First 10 of {len(table):,} rows. Full table: {OUTPUT_PATH.relative_to(ROOT)}\n")


if __name__ == "__main__":
    main()
