import json
from pathlib import Path

JAPAN_GROUPS = json.loads((Path(__file__).resolve().parents[1] / "data" / "japan_regions.json").read_text(encoding="utf-8"))
PREFECTURES = {p["code"]: p["name"] for group in JAPAN_GROUPS for p in group["regions"]}
# What each country calls its place levels below the country ("state", "county", "town" in the US).
PLACE_LEVELS = {code: levels for code, levels in json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "place_levels.json").read_text(encoding="utf-8")).items() if code != "_comment"}
COUNTRY_REGIONS = {
    "Japan": list(PREFECTURES.values()), "USA": ["California", "New Jersey"],
    "Germany": ["Berlin", "Hamburg", "North Rhine-Westphalia"], "Sweden": [],
}


def region_terms(region):
    """Accept both the public prefecture code and the board's location spelling."""
    normalized = region.strip().casefold()
    for code, name in PREFECTURES.items():
        if normalized in (code.casefold(), name.casefold()):
            return (name, code)
    return (region.strip(),)
