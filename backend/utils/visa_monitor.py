"""Conservative, persistent visa monitoring. Never infer law from a page diff."""
import hashlib
import io
import json
import logging
import math
import os
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

DATA = Path(__file__).resolve().parents[1] / "data"
GUIDES = json.loads((DATA / "visa_guides.json").read_text(encoding="utf-8"))
TRANSITIONS = json.loads((DATA / "visa_transitions.json").read_text(encoding="utf-8"))
# Editorial access reviews: origin -> {"reviewed": ISO time, "record": provenance ID, "decision": "permitted"}.
# A review clears 401/403 refusals recorded at or before its time; a later refusal holds the origin again.
ACCESS_REVIEWS = json.loads((DATA / "visa_access_reviews.json").read_text(encoding="utf-8"))
NOTICE = ("iJobBoard provides general information. Visa and work-permit rules can change and depend on your "
          "circumstances. Confirm your requirements with the official authority before paying fees, traveling, "
          "or starting work. For advice about your case, consult a qualified immigration professional. "
          "To the extent permitted by applicable law, CodeDiggs LLC disclaims liability for losses arising "
          "from reliance on this directory. Your non-waivable rights remain.")
AGENT = "iJobBoardVisaMonitor/1.0 (+https://ijoboard.com/terms; support@ijoboard.com)"
DAY = 86400
MAX_BYTES = 4_000_000
MAX_PDF_BYTES = 8_000_000
MAX_PDF_PAGES = 100
LOG = logging.getLogger("gunicorn.error.visa-monitor")


def stamp(now):
    return datetime.fromtimestamp(now, timezone.utc).isoformat()


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def snapshot(html, anchor, source_id=None, *, root_selector=None, keep_forms=False, required=()):
    doc = BeautifulSoup(html, "html.parser")
    # Some official CMS pages wrap substantive text inside a form. Only
    # explicitly reviewed sources may select a different root or keep it.
    root = doc.select_one(root_selector) if root_selector else (doc.select_one("main, [role=main], #content") or doc.body)
    if root is None:
        raise ValueError("missing document content")
    ignored = "script, style, noscript, nav, footer, header, [aria-hidden=true], .govuk-feedback"
    ignored += ", input, button, textarea, select" if keep_forms else ", form"
    for node in root.select(ignored):
        node.decompose()
    text = normalize(root.get_text(" ", strip=True))
    if len(text) < 80:
        raise ValueError("expected official passage not found: insufficient document text")
    folded = text.casefold()
    if normalize(anchor).casefold() not in folded:
        raise ValueError("expected official passage not found: anchor")
    missing = [str(i) for i, passage in enumerate(required)
               if normalize(passage).casefold() not in folded]
    if missing:
        # Report configured marker positions, never the fetched page or its contents.
        raise ValueError("expected official passage not found: required[" + ",".join(missing) + "]")
    result = {"digest": hashlib.sha256(text.encode("utf-8")).hexdigest()}
    if source_id == "gb-visitor":
        # This scope is deliberately narrow. Only an isolated change to the
        # explicit six-month standard visitor fee is unambiguous enough to
        # publish without an editorial review. Never generalize to other fees.
        pattern = r"A Standard Visitor visa costs £([0-9][0-9,]*(?:\.[0-9]{2})?) for up to 6 months\."
        matches = list(re.finditer(pattern, text))
        if len(matches) == 1:
            match = matches[0]
            amount = match.group(1)
            canonical = text[:match.start(1)] + "[FEE]" + text[match.end(1):]
            result["fee"] = amount
            result["context"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return result


def pdf_snapshot(data, anchor):
    """Hash the normalized official text, not PDF layout, signatures or metadata."""
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
    if not data.startswith(b"%PDF-"):
        raise ValueError("expected a PDF document")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted or not 0 < len(reader.pages) <= MAX_PDF_PAGES:
            raise ValueError("encrypted or oversized PDF")
        text = normalize(" ".join(page.extract_text() or "" for page in reader.pages))
    except (PdfReadError, OSError, UnicodeError) as error:
        raise ValueError("PDF text extraction failed") from error
    if len(text) < 80 or normalize(anchor).casefold() not in text.casefold():
        raise ValueError("expected official PDF passage not found")
    return {"digest": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def fingerprint(html, anchor):
    return snapshot(html, anchor)["digest"]


class CheckFailure(Exception):
    def __init__(self, message, delay=3600, block_host=False):
        super().__init__(message)
        self.delay = delay
        self.block_host = block_host


def get_bytes(session, url, *, robots=False, kind="html"):
    # The URLs are an editorial allowlist. Never follow an unreviewed redirect.
    if urlsplit(url).scheme != "https" or urlsplit(url).username:
        raise CheckFailure("not an approved HTTPS URL", DAY)
    with session.get(url, timeout=(10, 25), stream=True, allow_redirects=False) as response:
        if robots and response.status_code in (404, 410):
            return None
        if response.status_code != 200:
            delay = DAY if response.status_code in (401, 403) or 300 <= response.status_code < 400 else 3600
            retry = response.headers.get("Retry-After", "").strip()
            if retry.isascii() and retry.isdigit():
                delay = max(delay, int(retry))
            elif retry:
                from email.utils import parsedate_to_datetime
                try:
                    delay = max(delay, math.ceil(parsedate_to_datetime(retry).timestamp() - time.time()))
                except (ValueError, TypeError, OverflowError):
                    pass
            raise CheckFailure("HTTP " + str(response.status_code), delay,
                               block_host=response.status_code in (401, 403, 429, 503))
        content_type = response.headers.get("Content-Type", "").lower()
        if not robots:
            allowed = ("application/pdf", "application/octet-stream") if kind == "pdf" else ("html",)
            if not any(value in content_type for value in allowed):
                raise CheckFailure("unexpected content type", DAY)
        chunks = bytearray()
        max_bytes = MAX_PDF_BYTES if kind == "pdf" else MAX_BYTES
        for block in response.iter_content(32768):
            chunks.extend(block)
            if len(chunks) > max_bytes:
                raise CheckFailure("source exceeds size limit", DAY)
        return bytes(chunks)


def origin_of(url):
    parts = urlsplit(url)
    host = (parts.hostname or "").rstrip(".")
    if ":" in host:
        host = "[" + host + "]"
    port = "" if parts.port is None or (parts.scheme == "https" and parts.port == 443) else f":{parts.port}"
    return f"{parts.scheme}://{host}{port}"


def _epoch(value):
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.timestamp()


def _reviewed(origin, reason, recorded, reviews):
    """True when a documented access review postdates this refusal."""
    if reason not in ("HTTP 401", "HTTP 403"):
        return False
    review = reviews.get(origin)
    if not isinstance(review, dict) or review.get("decision") != "permitted" or not review.get("record"):
        return False
    reviewed, when = _epoch(review.get("reviewed")), _epoch(recorded)
    return reviewed is not None and when is not None and when <= reviewed


def origin_holds(state, now, reviews=None):
    """Recover holds from existing failure rows, without rewriting source histories.

    An explicit refusal requires access review. A temporary pause expires at
    the latest applicable backoff. A denied path in robots.txt is path-specific.
    A refusal is released only by an entry in visa_access_reviews.json dated
    after it; the state file and source rows are never edited to clear it.
    """
    reviews = ACCESS_REVIEWS if reviews is None else reviews
    holds = {}

    def keep(origin, reason, until, recorded=None):
        if _reviewed(origin, reason, recorded, reviews):
            return
        prior = holds.get(origin)
        if prior and (prior["until"] is None or (until is not None and until <= prior["until"])):
            return
        holds[origin] = {"reason": reason, "until": until}

    # Holds recorded against an origin outlive the source row that caused them.
    # A source ID that later points to another host, or a newer result for that
    # ID, must not erase the earlier decision about the original host.
    for origin, hold in state.get("origin_holds", {}).items():
        until = hold.get("until")
        if until is not None and until <= now:
            continue
        keep(origin, hold.get("reason"), until, hold.get("recorded"))
    for row in state["sources"].values():
        if row.get("status") != "failed" or not row.get("url"):
            continue
        reason = row.get("error")
        if reason in ("HTTP 401", "HTTP 403"):
            until = None
        elif reason in ("HTTP 429", "HTTP 503"):
            until = row.get("next_due")
            if until is not None and until <= now:
                continue
        else:
            continue
        keep(origin_of(row["url"]), reason, until, row.get("last_attempt"))
    return holds


def record_origin_hold(state, source, error, now, next_due):
    """Persist a refusal or pause for the source's origin, separately from its row.

    A refusal (401/403) has no expiry and is removed only by an editor after a
    documented access review. A temporary pause (429/503) expires at next_due.
    A later, weaker result never shortens or downgrades an existing hold.
    """
    reason = str(error)[:200]
    if reason in ("HTTP 401", "HTTP 403"):
        until = None
    elif reason in ("HTTP 429", "HTTP 503"):
        until = next_due
    else:
        return
    holds = state.setdefault("origin_holds", {})
    origin = origin_of(source["url"])
    prior = holds.get(origin)
    released = prior and _reviewed(origin, prior.get("reason"), prior.get("recorded"), ACCESS_REVIEWS)
    if prior and not released and (prior.get("until") is None or (until is not None and until <= prior["until"])):
        return
    holds[origin] = {"reason": reason, "until": until, "source": source["id"],
                     "url": source["url"], "recorded": stamp(now)}


def fetch_source(session, source, robots_cache):
    origin = origin_of(source["url"])
    if origin not in robots_cache:
        try:
            robots = get_bytes(session, origin + "/robots.txt", robots=True)
            parser = RobotFileParser()
            parser.parse((robots or b"").decode("utf-8", errors="replace").splitlines())
            robots_cache[origin] = parser
        except (CheckFailure, requests.RequestException) as error:
            robots_cache[origin] = error
    parser = robots_cache[origin]
    if isinstance(parser, Exception):
        raise parser
    if not parser.can_fetch(AGENT, source["url"]):
        raise CheckFailure("robots.txt disallows access", DAY)
    delay = parser.crawl_delay(AGENT) or 0
    rate = parser.request_rate(AGENT)
    if rate and rate.requests:
        delay = max(delay, rate.seconds / rate.requests)
    time.sleep(max(2, delay))
    try:
        kind = source.get("format", "html")
        data = get_bytes(session, source["url"], kind=kind)
        if kind == "pdf":
            return pdf_snapshot(data, source["anchor"])
        return snapshot(data, source["anchor"], source["id"],
                        root_selector=source.get("root_selector"),
                        keep_forms=source.get("keep_forms", False),
                        required=source.get("required", ()))
    except CheckFailure as error:
        if error.block_host:
            robots_cache[origin] = error
        raise


def empty_state():
    return {"sources": {}, "updates": {}, "overrides": {}, "verified": {}}


def load_state(path):
    try:
        state = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty_state()
    if not all(isinstance(state.get(k), dict) for k in empty_state()):
        raise ValueError("invalid visa state")
    if not isinstance(state.get("origin_holds", {}), dict):
        raise ValueError("invalid visa state")
    return state


def save_state(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, sort_keys=True)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def approved_transition(transitions, code, source, before, after, *, previous_event=None, repeated=False):
    """Match an explicitly reviewed exact transition; do not publish guessed edits."""
    for entry in transitions:
        if (entry.get("country"), entry.get("source"), entry.get("before"), entry.get("after")) != (
                code, source["id"], before, after):
            continue
        # An editorial approval belongs to the reviewed occurrence. A dated
        # approval for A -> B must not silently authorize a later A -> B.
        predecessor = entry.get("previous_event")
        if predecessor is not None and predecessor != previous_event:
            continue
        if repeated and (not previous_event or predecessor != previous_event):
            continue
        claims = {c["id"]: c for c in GUIDES[code]["claims"]}
        replacements = entry.get("replacements")
        if not isinstance(replacements, dict) or not replacements:
            continue
        if any(key not in claims or source["id"] not in claims[key]["sources"]
               or not isinstance(text, dict) or not text.get("en")
               for key, text in replacements.items()):
            continue
        if not all(entry.get(k) for k in ("affected", "summary", "heading", "reviewed")):
            continue
        if entry.get("url") != source["url"] and not (
                str(entry.get("url", "")).startswith(source["url"] + "#")):
            continue
        try:
            from datetime import date
            for key in ("announced", "effective", "reviewed"):
                if entry.get(key):
                    date.fromisoformat(entry[key])
        except (ValueError, TypeError):
            continue
        return entry
    return None


def visitor_fee_value(amount):
    """Return a comparison key for an unambiguous positive GBP amount."""
    if not isinstance(amount, str) or not re.fullmatch(
            r"(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+)(?:\.[0-9]{2})?", amount):
        return None
    # Ignore formatting-only differences without rounding or using floats.
    value = amount.replace(",", "").removesuffix(".00")
    return value if value != "0" else None


def confirmed_fee_change(state, source, previous, observed, now):
    if source["id"] != "gb-visitor" or not previous or not observed:
        return None
    old, new = previous.get("fee"), observed.get("fee")
    context = previous.get("context")
    if (not isinstance(context, str) or not re.fullmatch(r"[0-9a-f]{64}", context)
            or context != observed.get("context")):
        return None
    old_value, new_value = visitor_fee_value(old), visitor_fee_value(new)
    if not old_value or not new_value or old_value == new_value:
        return None
    claim = next(c for c in GUIDES["GB"]["claims"] if c["id"] == "gb-entry")
    versions = state["overrides"].get(claim["id"], [])
    values = versions[-1]["text"] if versions else claim["text"]
    if any(v["effective"] and v["effective"] > stamp(now)[:10] for v in versions):
        return None
    # Ensure the old fee matches the currently displayed claim in every
    # available language; a mismatch needs a person to reconcile it.
    replacements = {}
    for language, value in values.items():
        if language == "vi":
            separators = str.maketrans(",.", ".,")
            original = old.translate(separators) + " bảng Anh"
            target = new.translate(separators) + " bảng Anh"
        else:
            original, target = "£" + old, "£" + new
        # Never substitute part of a larger amount in a stale translation.
        token = r"(?<![\d.,])" + re.escape(original) + r"(?!\d|[.,]\d)"
        if value.count(original) != 1 or not re.search(token, value):
            return None
        replacements[language] = value.replace(original, target, 1)
    return {
        "country": "GB", "affected": "Applicants for the standard UK visitor visa for up to six months",
        "summary": f"The published six-month Standard Visitor visa fee changed from £{old} to £{new}. The official overview does not establish the announcement or effective date.",
        "heading": "If you have to apply for a Standard Visitor visa",
        "url": source["url"], "announced": None, "effective": None,
        "reviewed": stamp(now)[:10], "replacements": {claim["id"]: replacements},
    }


def previous_source_event(state, source, row):
    """Preserve old IDs; infer a legacy GB predecessor only from its own claim."""
    if row.get("last_event"):
        return row["last_event"]
    if source["id"] == "gb-visitor":
        versions = state["overrides"].get("gb-entry", [])
        if versions:
            event = versions[-1].get("event")
            item = state["updates"].get(event, {})
            if item.get("country") == "GB" and item.get("url") == source["url"]:
                return event
    return None


def defer_review(row, digest):
    row["pending"] = digest
    row["status"] = "review"
    return "review"


def apply_success(state, code, source, observed, now, transitions=None):
    if transitions is None:
        transitions = TRANSITIONS
    if isinstance(observed, str):
        observed = {"digest": observed}
    digest = observed["digest"]
    row = state["sources"].setdefault(source["id"], {})
    row.update(country=code, url=source["url"], last_attempt=stamp(now),
               last_success=stamp(now), next_due=now + DAY, status="ok", failures=0)
    row.pop("error", None)
    baseline = row.get("baseline")
    if baseline is None:
        row["baseline"] = digest
        row["observation"] = observed
        row["baseline_at"] = stamp(now)
        # Do not silently trust a first observed price that conflicts with the
        # editorial guide. It remains a baseline, but flagged for review.
        if source["id"] == "gb-visitor" and observed.get("fee") != "135":
            row["baseline_mismatch"] = True
            row["status"] = "review"
        return row["status"] if row["status"] == "review" else "baseline"
    if baseline == digest:
        row.pop("pending", None)
        if row.get("baseline_mismatch"):
            row["status"] = "review"
            return "review"
        return "unchanged"
    # Preserve the historical ID of a first edge. For a genuine later
    # recurrence, include its confirmed predecessor, so a reversal followed
    # by the same change cannot leave the public claim stale.
    edge = hashlib.sha256(f'{code}/{source["id"]}/{baseline}/{digest}'.encode()).hexdigest()
    repeated = edge in state["updates"]
    predecessor = previous_source_event(state, source, row)
    entry = approved_transition(transitions, code, source, baseline, digest,
                                previous_event=predecessor, repeated=repeated)
    if entry is None and not row.get("baseline_mismatch"):
        entry = confirmed_fee_change(state, source, row.get("observation"), observed, now)
    if entry is None:
        return defer_review(row, digest)
    if repeated and not predecessor:
        # A legacy state without a reliable occurrence predecessor cannot
        # distinguish a repeat from an inconsistent prior write.
        return defer_review(row, digest)
    key = hashlib.sha256(f"{edge}/{predecessor}".encode()).hexdigest() if repeated else edge
    if key in state["updates"]:
        # Do not advance the baseline without applying its corresponding
        # guide replacement. An impossible collision is a review case.
        return defer_review(row, digest)
    state["updates"][key] = {k: entry.get(k) for k in (
        "country", "affected", "summary", "heading", "url", "announced", "effective")}
    state["updates"][key]["published"] = stamp(now)
    for claim_id, values in entry["replacements"].items():
        versions = state["overrides"].setdefault(claim_id, [])
        versions.append({"text": values, "effective": entry.get("effective"),
                         "reviewed": entry["reviewed"], "event": key})
        state["verified"][claim_id] = entry["reviewed"]
    row["last_event"] = key
    row["baseline"] = digest
    row["observation"] = observed
    row.pop("baseline_mismatch", None)
    row.pop("pending", None)
    return "published"


def apply_failure(state, code, source, error, now):
    row = state["sources"].setdefault(source["id"], {})
    failures = row.get("failures", 0) + 1
    delay = max(getattr(error, "delay", 3600), min(DAY, 3600 * 2 ** min(failures - 1, 5)))
    row.update(country=code, url=source["url"], last_attempt=stamp(now), status="failed",
               error=str(error)[:200], failures=failures, next_due=now + delay)
    record_origin_hold(state, source, error, now, now + delay)
    # Do not erase baseline, last success, pending review, public summaries or notices.


def run_due(path, *, clock=time.time, fetch=fetch_source):
    import fcntl
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        state = load_state(path)
        holds = origin_holds(state, clock())
        with requests.Session() as session:
            session.headers.update({"User-Agent": AGENT, "Accept": "text/html, application/pdf;q=0.9, text/plain;q=0.8"})
            cache = {}
            for code, guide in GUIDES.items():
                for source in guide["sources"]:
                    # Explicit access denials are not transient outages. Retain
                    # the editorial guide and historical observations, but do
                    # not contact manually monitored sources until reviewed.
                    if source.get("monitoring") == "manual":
                        continue
                    if origin_of(source["url"]) in holds:
                        continue
                    now = clock()
                    if state["sources"].get(source["id"], {}).get("next_due", 0) > now:
                        continue
                    try:
                        observed = fetch(session, source, cache)
                        outcome = apply_success(state, code, source, observed, clock())
                        if outcome == "review":
                            row = state["sources"][source["id"]]
                            LOG.warning("visa review %s before=%s after=%s initial_mismatch=%s previous_event=%s",
                                        source["id"], row["baseline"], row.get("pending"),
                                        row.get("baseline_mismatch", False),
                                        previous_source_event(state, source, row))
                        else:
                            LOG.info("visa check %s %s", source["id"], outcome)
                    except (CheckFailure, requests.RequestException, ValueError) as error:
                        apply_failure(state, code, source, error, clock())
                        holds = origin_holds(state, clock())
                        LOG.warning("visa check %s failed: %s", source["id"], str(error)[:200])
                    save_state(path, state)


def state_path(app):
    from extensions import db
    if app.config.get("VISA_STATE_PATH"):
        return Path(app.config["VISA_STATE_PATH"])
    with app.app_context():
        filename = db.engine.url.database
    if not filename or filename == ":memory:" or app.config.get("PUBLIC_PREVIEW"):
        return None
    return Path(filename).parent / "visa-monitor-v1.json"


def read_public_state(app):
    path = state_path(app)
    return load_state(path) if path else empty_state()


def run_loop(app):
    path = state_path(app)
    if path is None:
        return
    while True:
        try:
            run_due(path)
        except Exception:
            LOG.exception("visa monitoring cycle failed; existing verified guidance retained")
        time.sleep(300)
