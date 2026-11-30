import csv
import sys

import click
from flask.cli import with_appcontext

from routes.job_routes import country_counts
from utils.countries import COUNTRIES, find_country
from utils.source_policy import grants, market_sources


@click.command("source-coverage")
@click.option("--country", metavar="NAME_OR_CODE", help="Show a single country or territory.")
@with_appcontext
def source_coverage(country):
    """Report source review and actual listings for each ISO country or territory."""
    selected = find_country(country)
    if country and not selected:
        raise click.BadParameter("Unknown country or territory", param_hint="--country")
    entries = [selected] if selected else sorted(COUNTRIES.values(), key=lambda c: c.code)
    approvals = grants()
    counts = country_counts()
    out = csv.writer(sys.stdout)
    out.writerow(["code", "country", "authorized domestic sources", "disabled sources", "under review", "visible listings", "coverage"])
    for country in entries:
        code = country.code
        opened, held, unverified = market_sources(code, approvals)
        total = counts.get(country.name, 0)
        if opened:
            status = "has authorized domestic source"
        elif total:
            status = "workplace listings only"
        elif held:
            status = "sources awaiting authorization or restricted"
        else:
            status = "domestic source unverified"
        out.writerow([code, country.name, " ".join(opened), " ".join(held), " ".join(unverified), total, status])
