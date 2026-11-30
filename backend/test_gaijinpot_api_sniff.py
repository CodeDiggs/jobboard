"""Preview parsed listings from the offline GaijinPot fixture."""
from pathlib import Path

from utils.scrape_gaijinpot import parse_page

if __name__ == "__main__":
    rows, _ = parse_page(Path(__file__).with_name("gaijinpot_dump.html").read_text(encoding="utf-8"))
    for row in rows[:5]:
        print(row["id"], row["title"])
