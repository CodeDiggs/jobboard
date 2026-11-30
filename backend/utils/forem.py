"""The separately licensed Belgian collection from Le Forem."""
import fcntl
import hashlib
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from datetime import date, datetime
from itertools import chain
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryFile
from zoneinfo import ZoneInfo

import ijson
from flask import current_app

from extensions import db
from utils.feed_common import fetch_response

SOURCE = "https://www.leforem.be/open-data.html"
DATASET = "https://leforem-digitalwallonia.opendatasoft.com/api/explore/v2.1/catalog/datasets/offres-d-emploi-forem"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
CREDIT = "Le Forem · CC BY-SA 4.0 · selected fields, Belgian workplaces and open publication dates"
LINK = "https://www.leforem.be/recherche-offres/offre-detail/"
REGIONS = {"BE1": "Brussels-Capital Region", "BE2": "Flanders", "BE3": "Wallonia"}
ZONE = ZoneInfo("Europe/Brussels")
FIELDS = "numerooffreforem,titreoffre,lieuxtravailregionnuts,nomemployeur,datedebutdiffusion,datefindiffusion,url"


def collection_path():
    custom = current_app.config.get("FOREM_COLLECTION_PATH")
    if custom:
        return Path(custom)
    filename = db.engine.url.database
    if db.engine.dialect.name == "sqlite":
        if not filename or filename == ":memory:":
            return None
        return Path(filename).with_suffix(".leforem.sqlite3")
    return Path(current_app.instance_path) / "leforem.sqlite3"


@contextmanager
def open_collection():
    path = collection_path()
    if path is None or not path.is_file():
        yield None
        return
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        yield conn


def edition():
    with open_collection() as conn:
        return conn.execute("SELECT edition FROM publication").fetchone()[0] if conn else None


def version():
    path = collection_path()
    if path is not None and path.is_file():
        return path.stat().st_mtime_ns, datetime.now(ZONE).date().isoformat()
    return None


def store_collection(path, data, published, digest=None):
    # A completed, immutable file lets existing readers finish their own edition.
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".forem-", delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        with closing(sqlite3.connect(staged)) as conn:
            conn.executescript("""
                CREATE TABLE publication (edition TEXT NOT NULL, digest TEXT);
                CREATE TABLE ads (id INTEGER PRIMARY KEY, title TEXT NOT NULL, company TEXT,
                    starts TEXT NOT NULL, ends TEXT NOT NULL, regions TEXT NOT NULL);
                CREATE INDEX ad_dates ON ads(ends, starts);
            """)
            events = ijson.parse(data)
            first = next(events, None)
            if first != ("", "start_array", None):
                raise ValueError("Expected the complete Belgian vacancy export")
            count = 0
            for item in ijson.items(chain([first], events), "item"):
                nuts = item["lieuxtravailregionnuts"] or []
                if not isinstance(nuts, list):
                    raise ValueError("Unrecognized workplace codes")
                if "BE" not in nuts:
                    continue
                ref = str(item["numerooffreforem"])
                title = (item["titreoffre"] or "").strip()
                if (not title or not ref.isascii() or not ref.isdecimal() or item["url"] != LINK + ref):
                    raise ValueError("Unrecognized Belgian vacancy reference")
                starts, ends = (date.fromisoformat(item[k]) for k in ("datedebutdiffusion", "datefindiffusion"))
                regions = ",".join(code for code in REGIONS if code in nuts)
                conn.execute("INSERT INTO ads VALUES (?, ?, ?, ?, ?, ?)",
                             (int(ref), title, item["nomemployeur"], starts.isoformat(), ends.isoformat(), regions))
                count += 1
            if not count:
                raise ValueError("The export had no identifiable Belgian vacancies")
            conn.execute("INSERT INTO publication VALUES (?, ?)", (published, digest))
            conn.commit()
        os.replace(staged, path)
        return count
    finally:
        staged.unlink(missing_ok=True)


def refresh_forem():
    path = collection_path()
    if path is None:
        return
    with fetch_response(DATASET) as response:
        metadata = response.json()["metas"]["default"]
    if metadata["license"] != "CC BY-SA 4.0" or metadata["publisher"] != "Le Forem":
        raise ValueError("Belgian publication terms or publisher changed")
    published = datetime.fromisoformat(metadata["data_processed"])
    if published.tzinfo is None:
        raise ValueError("Missing time zone on the Belgian edition")
    with open_collection() as conn:
        previous = conn.execute("SELECT * FROM publication").fetchone() if conn else None
    if previous and published < datetime.fromisoformat(previous["edition"]):
        return
    # The publisher can add, edit or withdraw ads while data_processed still
    # names the same edition. Compare the actual export in stable record order.
    query = {"select": FIELDS, "where": "lieuxtravailregionnuts='BE'", "order_by": "numerooffreforem"}
    with fetch_response(DATASET + "/exports/json", params=query, stream=True) as response, TemporaryFile() as data:
        checksum = hashlib.sha256()
        for chunk in response.iter_content(chunk_size=65536):
            checksum.update(chunk)
            data.write(chunk)
        digest = checksum.hexdigest()
        if (previous and previous["edition"] == published.isoformat()
                and "digest" in previous.keys() and previous["digest"] == digest):
            return
        data.seek(0)
        count = store_collection(path, data, published.isoformat(), digest)
    current_app.logger.info("Published %s Belgian vacancies from Le Forem", count)


def run_forem_loop(app):
    # Keep slow national imports independent of the Belgian edition check.
    with app.app_context():
        path = collection_path()
    if path is None:
        return
    while True:
        try:
            with path.with_suffix(".lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with app.app_context():
                    refresh_forem()
        except BlockingIOError:
            pass
        except Exception as error:
            app.logger.warning("Belgian collection refresh delayed: %s", error)
        time.sleep(300)


def filters(region=""):
    today = datetime.now(ZONE).date().isoformat()
    clause, params = "starts <= ? AND ends > ?", [today, today]
    if region:
        code = next((key for key, name in REGIONS.items() if name.casefold() == region.casefold()), None)
        if not code:
            return "0", []
        clause += " AND instr(regions, ?) > 0"
        params.append(code)
    return clause, params


def country_count(region=""):
    with open_collection() as conn:
        where, params = filters(region)
        return conn.execute("SELECT count(*) FROM ads WHERE " + where, params).fetchone()[0] if conn else 0


def public_job(row, *, summary=False):
    regions = [REGIONS[code] for code in row["regions"].split(",") if code]
    job = {"id": "forem-" + str(row["id"]), "source": "leforem", "source_name": "Le Forem",
            "credit": CREDIT, "source_url": SOURCE, "terms_url": LICENSE, "country": "Belgium",
            "region": ", ".join(regions), "title": row["title"], "company": row["company"],
            "apply_url": LINK + str(row["id"]), "application_method": "publisher",
            "published_from": row["starts"], "withdraw_on": row["ends"]}
    if summary:
        job.pop("apply_url")
    else:
        job["description"] = None
    return job
