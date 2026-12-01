"""On-demand translations of the display fields of already-visible listings."""
import re
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from hashlib import sha256
from html import escape
from threading import Lock
from time import monotonic

import requests
from bs4 import BeautifulSoup
from flask import current_app

from utils.countries import country_code
from utils.site_language import LANGUAGES

TRANSLATE_URL = "https://api.cognitive.microsofttranslator.com/translate"
FIELDS = ("title", "description", "salary_text", "visa_type")
MAX_CHARS = 45000  # Includes the markup, below the 50,000-character provider limit.
CACHE_TTL = 3600
# Amounts, deadlines, codes, and contact details stay verbatim when the surrounding prose changes.
FACT = re.compile(
    r"https?://[^\s<>]+|[\w.%+\-]+@[\w.\-]+\.\w+"
    r"|(?<![A-Za-z0-9])(?:[A-Z]+[-/]?\d+[A-Z0-9/-]*|USD|EUR|GBP|CZK|MYR|JPY|CNY|VND|Kč)(?![A-Za-z0-9])"
    r"|\d+(?:(?:[,.\-–/:]|[ \u00a0\u202f](?=\d{3}(?!\d)))\d+)*(?:\s?[%‰])?|[$€£¥₹₩₫]"
)


def protected_html(text):
    parts, start = [], 0
    for match in FACT.finditer(text):
        parts.extend((escape(text[start:match.start()]), '<span class="notranslate">',
                      escape(match.group()), "</span>"))
        start = match.end()
    parts.append(escape(text[start:]))
    return "<div>" + "".join(parts).replace("\n", "<br/>") + "</div>"


def fragments(text):
    """Preserve paragraph/word boundaries when a single description exceeds a request."""
    if len(protected_html(text)) <= MAX_CHARS:
        yield text
        return
    middle = len(text) // 2
    split = text.rfind("\n", middle // 2, middle + 1)
    if split < 0:
        split = text.rfind(" ", middle // 2, middle + 1)
    split = split + 1 if split >= 0 else middle
    yield from fragments(text[:split])
    yield from fragments(text[split:])


def batches(texts):
    batch, length = {}, 0
    for text in dict.fromkeys(texts):
        html = protected_html(text)
        if batch and (length + len(html) > MAX_CHARS or len(batch) == 100):
            yield batch
            batch, length = {}, 0
        batch[text] = html
        length += len(html)
    if batch:
        yield batch


def fetch_batch(batch, target):
    headers = {"Ocp-Apim-Subscription-Key": current_app.config["TRANSLATOR_KEY"]}
    if region := current_app.config.get("TRANSLATOR_REGION"):
        headers["Ocp-Apim-Subscription-Region"] = region
    # No 'from' parameter: the service detects the language of each input field.
    response = requests.post(TRANSLATE_URL, params={"api-version": "3.0", "to": target, "textType": "html"},
                             headers=headers, json=[{"Text": html} for html in batch.values()],
                             timeout=(2, 5), allow_redirects=False)
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or len(rows) != len(batch):
        raise ValueError("Translation response does not match the requested fields")
    result = {}
    for source, row in zip(batch, rows):
        if not isinstance(row, dict):
            continue
        detection = row.get("detectedLanguage")
        if isinstance(detection, dict) and isinstance(score := detection.get("score"), (int, float)) and score < 0.6:
            continue
        translations = row.get("translations")
        if not isinstance(translations, list):
            continue
        for item in translations:
            if not isinstance(item, dict) or item.get("to") != target or not isinstance(item.get("text"), str):
                continue
            html = BeautifulSoup(item["text"], "html.parser")
            if Counter(node.get_text() for node in html.select(".notranslate")) != Counter(FACT.findall(source)):
                continue
            for br in html.find_all("br"):
                br.replace_with("\n")
            value = html.get_text().strip()
            if value and Counter(re.findall(r"\d+", value)) == Counter(re.findall(r"\d+", source)):
                result[source] = value
                break
    return result


@dataclass
class TranslationCache:
    # Per-language locks keep requests for unrelated languages independent.
    entries: OrderedDict = field(default_factory=OrderedDict)
    lock: Lock = field(default_factory=Lock)
    size: int = 0
    retry_at: float = 0

    def remember(self, key, value):
        weight = len(value.encode("utf-8"))
        if key in self.entries:
            self.size -= self.entries.pop(key)[2]
        self.entries[key] = (monotonic(), value, weight)
        self.size += weight
        while self.size > 1_000_000 or len(self.entries) > 2048:
            self.size -= self.entries.popitem(last=False)[1][2]


def translations_for(texts, target):
    if not current_app.config.get("TRANSLATOR_KEY") or not texts:
        return {}
    caches = current_app.extensions.setdefault("listing_translations", {})
    cache = caches.setdefault(target, TranslationCache())
    result = {}
    # Concurrent requests for the same fields share the completed result.
    if not cache.lock.acquire(timeout=7):
        return result
    try:
        keys = {text: sha256(text.encode()).digest() for text in texts}
        now = monotonic()
        for text, key in keys.items():
            cached = cache.entries.get(key)
            if cached and now - cached[0] < CACHE_TTL:
                result[text] = cached[1]
                cache.entries.move_to_end(key)
        if now < cache.retry_at:
            return result
        split = {text: list(fragments(text)) for text in texts if text not in result}
        pieces = {}
        for batch in batches(part.strip() for parts in split.values() for part in parts if part.strip()):
            try:
                pieces.update(fetch_batch(batch, target))
            except (requests.RequestException, ValueError):
                cache.retry_at = monotonic() + 30
                break
        for text, parts in split.items():
            if all(not part.strip() or part.strip() in pieces for part in parts):
                value = "".join(part.replace(part.strip(), pieces[part.strip()], 1) if part.strip() else part
                                for part in parts)
                result[text] = value
                cache.remember(keys[text], value)
        return result
    finally:
        cache.lock.release()


def translate_listings(listings, target, *, summary=False):
    """The canonical fields, source credits, application URLs, and export routes stay intact."""
    if target not in LANGUAGES or not listings:
        return listings
    display_fields = ("title", "salary_text") if summary else FIELDS
    originals = [{key: row[key] for key in display_fields if isinstance(row.get(key), str) and row[key].strip()}
                 for row in listings]
    translated = translations_for(dict.fromkeys(text for fields in originals for text in fields.values()), target)
    for row, source in zip(listings, originals):
        fields = {key: translated[text] for key, text in source.items() if text in translated and translated[text] != text}
        missing = [key for key, text in source.items() if text not in translated]
        row["translation"] = {"language": target, "fields": fields, "complete": not missing, "missing": missing}
        for place in [row, *row.get("locations", [])]:
            if place.get("country"):
                place["country_code"] = country_code(place["country"])
    return listings
