"""Audit every native/Le Forem export record locally; write IDs and coverage, never job text."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import ijson
from babel.numbers import NumberFormatError, parse_decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.listing_translation import FIELDS, description_units
from utils.published_fields import FEED_CURRENCIES, NUMBER_SEPARATORS, employer_passage, published_pay, salary_disclosure, swedish_date_notice
from utils.site_language import LANGUAGES, formatting_locale
from utils.taiwan_pay import pay_disclosure
from utils.translation_constraints import constrained_text
from utils.translation_text import facts_preserved, fixed_translation, listing_field


def open_export(path):
    return gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb")


def records(native, belgian):
    with open_export(native) as stream:
        yield from ijson.items(stream, "item")
    with open_export(belgian) as stream:
        yield from (json.loads(line) for line in stream if line.strip())


def disclosed_salary_matches(field, language, value):
    # Count the bounds, monthly cap and any numeric benefits independently of
    # the renderer. For source-language English, the publisher's spacing is valid.
    if value == field.text:
        return salary_disclosure(field.text)[0]["language"] == language
    numeral = r"[0-9]+(?:(?:[.,]|[ \u00a0\u202f](?=[0-9]{3}(?![0-9])))[0-9]+)*"
    before = [Decimal("".join(v.split()).replace(",", ".")) for v in re.findall(numeral, field.text)]
    try:
        after = [parse_decimal(v, locale=formatting_locale(language)) for v in re.findall(numeral, value)]
    except NumberFormatError:
        return False
    codes = r"EUR|NOK|SEK|DKK"
    return (before == after and value == published_pay(field.text, language, field.source)
            and set(re.findall(codes, field.text.replace("euro", "EUR"))) == set(re.findall(codes, value)))


def reviewed_facts_match(field, language, value):
    if field.kind == "description" and field.source == "platsbanken":
        calendar_text = swedish_date_notice(field.text, language)
        if calendar_text is not None:
            return value == calendar_text
    if field.kind == "salary_text":
        if field.source == "platsbanken" and salary_disclosure(field.text):
            return disclosed_salary_matches(field, language, value)
        if field.source == "taiwanjobs" and (expected := pay_disclosure(field.text, language)) is not None:
            # The source can express ten thousand as one 萬.
            return value == expected
        currency = field.text.removeprefix("From ").removeprefix("Up to ").partition(" ")[0]
        if currency == FEED_CURRENCIES.get(field.source):
            expected = published_pay(field.text, language, field.source)
            if expected is not None:
                original_notation = value
                if language == "vi":
                    original_notation = re.sub(r"(?<=\d)[.,](?=\d)", lambda m: m[0].translate(NUMBER_SEPARATORS), value)
                return value == expected and facts_preserved(field.text, original_notation)
    if language == "vi":
        expected = None
        if field.kind == "description" and field.text.startswith("Annual wellness allowance of "):
            expected = employer_passage(field.text, language, field.source, field.employer)
        if expected is not None:
            in_source_notation = re.sub(r"(?<=\d)[.,](?=\d)", lambda m: m[0].translate(NUMBER_SEPARATORS), value)
            return value == expected and facts_preserved(field.text, in_source_notation)
    return facts_preserved(field.text, value)


def constrained_status(field, language):
    plan = constrained_text(field, language)
    if plan is not None and plan.entirely_known:
        return "reviewed" if plan.restore(plan.text) else "failed"
    return "pending"


@lru_cache(maxsize=4096)
def review_status(field, language):
    value = fixed_translation(field, language)
    if value is not None:
        return "reviewed" if value == field.text or reviewed_facts_match(field, language, value) else "failed"
    if field.kind == "description":
        units = description_units(field, language)
        if units:
            for _, unit in units:
                if unit is None:
                    continue
                wording = fixed_translation(unit, language)
                if wording is None:
                    status = constrained_status(unit, language)
                    if status != "reviewed":
                        return status
                    continue
                if wording != unit.text and not reviewed_facts_match(unit, language, wording):
                    return "failed"
            return "reviewed"
    return constrained_status(field, language)


def audit(rows, writer):
    languages = list(LANGUAGES)
    writer.writerow(["source", "listing_id", "content_sha256", "present_fields", *languages])
    seen = set()
    present = Counter()
    covered = Counter()
    covered_by_language = {lang: Counter() for lang in languages}
    pairs = Counter()
    errors = Counter()
    for row in rows:
        source, identifier = row.get("source") or "local", str(row["id"])
        identity = source, identifier
        if identity in seen:
            raise ValueError(f"Duplicate listing in snapshot: {identity}")
        seen.add(identity)
        fields = [listing_field(row, key) for key in FIELDS if isinstance(row.get(key), str) and row[key].strip()]
        present.update(f.kind for f in fields)
        original_text = {field.kind: field.text for field in fields}
        if any(field.employer for field in fields):
            original_text['company'] = row['company']
        fingerprint = hashlib.sha256(json.dumps(original_text, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
        statuses = []
        for language in languages:
            pending, failed = [], []
            for field in fields:
                status = review_status(field, language)
                if status == "pending":
                    pending.append(field.kind)
                elif status == "failed":
                    failed.append(field.kind)
                    errors[field.kind] += 1
                else:
                    covered[field.kind] += 1
                    covered_by_language[language][field.kind] += 1
            if failed:
                status = "FACT CHECK FAILED " + " ".join(failed)
            else:
                status = " ".join(pending) if pending else "reviewed"
            statuses.append(status)
            pairs[language, status] += 1
        writer.writerow([source, identifier, fingerprint, " ".join(f.kind for f in fields), *statuses])
    return {
        "listings": len(seen), "languages": languages, "populated_fields": dict(present),
        "reviewed_field_translations": dict(covered), "failed_fact_checks": dict(errors),
        "reviewed_fields_by_language": covered_by_language,
        "fully_reviewed_listings_by_language": {lang: pairs[lang, "reviewed"] for lang in languages},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path, help="Canonical JSON array from /api/jobs, optionally gzip-compressed")
    parser.add_argument("belgian", type=Path, help="NDJSON from /api/collections/leforem/download, optionally gzip-compressed")
    parser.add_argument("csv", type=Path, help="Output .csv or .csv.gz; cells list fields still needing linguistic review")
    args = parser.parse_args()
    opener = gzip.open if args.csv.suffix == ".gz" else open
    with opener(args.csv, "wt", encoding="utf-8", newline="") as output:
        result = audit(records(args.native, args.belgian), csv.writer(output))
    print(json.dumps(result, indent=2))
    return int(bool(result["failed_fact_checks"]))


if __name__ == "__main__":
    raise SystemExit(main())
