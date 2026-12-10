"""Reviewed whole-line English employment labels; preserve contact facts and markers."""
import json
import re
from pathlib import Path

TERMS = json.loads((Path(__file__).resolve().parents[1] / "data" /
                    "reviewed_english_short_terms.json").read_text(encoding="utf-8"))

# Only pictographs, joiners, variation selectors and explicit list markers
# can precede a recognized label. A negation or other word cannot be skipped.
MARKER = r"(?P<marker>(?:(?:[\U0001F300-\U0001FAFF\u2600-\u27BF\u200D\uFE0F•▪*–-]+)[ \t]+)?)"
EMAIL = re.compile(MARKER + r"Email:[ \t]*(?P<address>[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24})", re.I)
BENEFIT = re.compile(MARKER + r"(?P<label>Generous wellness allowance|Insurance package)(?P<end>[.]?)", re.I)


def english_short_statement(text, target):
    if len(text) > 300 or "\n" in text or "\r" in text:
        return None
    if match := EMAIL.fullmatch(text):
        if target == "en":
            return text
        return match["marker"] + TERMS["email"][target] + ": " + match["address"]
    if match := BENEFIT.fullmatch(text):
        if target == "en":
            return text
        key = "wellness" if match["label"].casefold().startswith("generous") else "insurance"
        ending = "。" if match["end"] and target in ("ja", "zh-Hans", "zh-Hant") else match["end"]
        return match["marker"] + TERMS[key][target] + ending
    return None
