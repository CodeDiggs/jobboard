"""Inspect the saved GaijinPot fixture without making a network request."""
from pathlib import Path

from utils.scrape_gaijinpot import parse_page

if __name__ == "__main__":
    rows, next_page = parse_page(Path(__file__).with_name("gaijinpot_dump.html").read_text(encoding="utf-8"))
    print(f"{len(rows)} saved listing cards. Next page in fixture: {next_page}")
