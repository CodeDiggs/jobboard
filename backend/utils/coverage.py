import csv
import sys

import click
import pycountry
from flask.cli import with_appcontext

from routes.job_routes import country_counts
from utils.feed_common import country_code
from utils.source_policy import CATALOG, authorized, grants


@click.command("source-coverage")
@with_appcontext
def source_coverage():
    """Report source review and actual listings for each ISO country or territory."""
    approvals = grants()
    counts = {country_code(name): total for name, total in country_counts().items()}
    out = csv.writer(sys.stdout)
    out.writerow(["code", "country", "authorized domestic sources", "disabled sources", "under review", "visible listings", "coverage"])
    entries = [(c.alpha_2, c.name) for c in pycountry.countries]
    if counts.get("XK"):
        entries.append(("XK", "Kosovo"))
    for code, name in sorted(entries):
        sources = [k for k, v in CATALOG.items() if code in v["markets"]]
        opened = [k for k in sources if authorized(k, approvals) and
                  (CATALOG[k]["access"] == "open" or any(m in approvals[k]["markets"] for m in (code, "*")))]
        held = [k for k in sources if k not in opened and CATALOG[k]["access"] != "review"]
        unverified = [k for k in sources if CATALOG[k]["access"] == "review"]
        total = counts.get(code, 0)
        if opened:
            status = "has authorized domestic source"
        elif total:
            status = "workplace listings only"
        elif held:
            status = "sources awaiting authorization or restricted"
        else:
            status = "domestic source unverified"
        out.writerow([code, name, " ".join(opened), " ".join(held), " ".join(unverified), total, status])
