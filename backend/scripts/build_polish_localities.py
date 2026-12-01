"""Build our compact name index from a downloaded TERYT SIMC CSV."""
import argparse
import csv
import gzip
import unicodedata
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8-sig", newline="") as source:
        dialect = csv.Sniffer().sniff(source.readline(), delimiters=",;")
        source.seek(0)
        rows = csv.DictReader(source, dialect=dialect)
        column = "NAZWA" if "NAZWA" in rows.fieldnames else "name"
        names = {unicodedata.normalize("NFC", row[column].strip()) for row in rows}
    if "" in names or not {"Warszawa", "Kraków", "Gdańsk", "Pass"} <= names:
        raise ValueError("Expected a nationwide SIMC locality register")
    output = Path(__file__).resolve().parents[1] / "data" / "polish-localities.txt.gz"
    output.write_bytes(gzip.compress(("\n".join(sorted(names)) + "\n").encode(), mtime=0))


if __name__ == "__main__":
    main()
