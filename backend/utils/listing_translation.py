"""On-demand translations of the display fields of already-visible listings."""
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from hashlib import sha256
from html import escape
from pathlib import Path
from threading import Lock
from time import monotonic

import requests
from bs4 import BeautifulSoup
from flask import current_app

from utils.countries import country_code
from utils.published_fields import reviewed_description_parts
from utils.site_language import LANGUAGES, match_language
from utils.translation_text import FACT, fixed_translation, listing_field, plausible_output

TRANSLATE_URL = "https://api.cognitive.microsofttranslator.com/translate"
FIELDS = ("title", "description", "salary_text", "visa_type")
MAX_CHARS = 45000  # Includes the markup, below the 50,000-character provider limit.
CACHE_TTL = 3600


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
            detected = detection.get("language") if isinstance(detection, dict) else None
            if (isinstance(detected, str) and match_language(detected) != target
                    and value.casefold() == source.strip().casefold()):
                continue
            if value and plausible_output(source, value, target):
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

    def lookup(self, keys, ttl=None):
        result = {}
        now = monotonic()
        for field, key in keys.items():
            entry = self.entries.get(key)
            if entry and (ttl is None or now - entry[0] < ttl):
                result[field] = entry[1]
                self.entries.move_to_end(key)
        return result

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
        result = cache.lookup(keys, CACHE_TTL)
        if monotonic() < cache.retry_at:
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


BACKEND = Path(__file__).resolve().parents[1]


def memory_available():
    # Account for reclaimable file cache on a small Linux web instance.
    for base, used, maximum, inactive in (
        (Path('/sys/fs/cgroup'), 'memory.current', 'memory.max', 'inactive_file'),
        (Path('/sys/fs/cgroup/memory'), 'memory.usage_in_bytes', 'memory.limit_in_bytes', 'total_inactive_file'),
    ):
        try:
            limit = (base / maximum).read_text().strip()
            if limit == 'max':
                return True
            usage = int((base / used).read_text())
            stats = dict(line.split() for line in (base / 'memory.stat').read_text().splitlines())
            return int(limit) - usage + int(stats.get(inactive, 0)) >= 160 * 1024**2
        except (OSError, ValueError):
            continue
    return True


def run_local_fields(fields, target):
    store = current_app.config.get('TRANSLATION_MODEL_DIR') or str(Path(tempfile.gettempdir()) / 'ijoboard-translation-v1')
    try:
        process = subprocess.run([sys.executable, '-m', 'utils.offline_translation', store], cwd=BACKEND,
                                 env={**os.environ, 'MALLOC_ARENA_MAX': '1', 'PYTHONDONTWRITEBYTECODE': '1'},
                                 input=json.dumps({'fields': fields, 'target': target}).encode(),
                                 stdout=subprocess.PIPE, timeout=30, check=False)
        output = process.stdout
        if process.returncode:
            current_app.logger.warning('Local listing translation exited with status %d', process.returncode)
    except subprocess.TimeoutExpired as error:
        output = error.stdout or b''  # Already completed fields can still be displayed.
        current_app.logger.warning('Local listing translation reached its time budget')
    except OSError:
        return {}
    result = {}
    for line in output.splitlines():
        try:
            index, value = json.loads(line)
            if type(index) is int and 0 <= index < len(fields) and isinstance(value, str) and value:
                result[fields[index]] = value
        except (ValueError, TypeError, UnicodeError):
            continue
    return result


def local_translations(fields, target):
    if not fields or not current_app.config['LOCAL_TRANSLATION_ENABLED']:
        return {}
    # One child across all languages. Native weights are released as soon as its batch finishes.
    lock = current_app.extensions.setdefault('local_translation_lock', Lock())
    caches = current_app.extensions.setdefault('local_listing_translations', {})
    cache = caches.setdefault(target, TranslationCache())
    keys = {field: sha256(json.dumps(field, ensure_ascii=False).encode()).digest() for field in fields}
    with cache.lock:
        result = cache.lookup(keys)
    if len(result) == len(keys):
        return result
    if not lock.acquire(timeout=5):
        with cache.lock:
            return cache.lookup(keys)
    try:
        with cache.lock:
            result = cache.lookup(keys)
        budget = 24000
        pending = []
        for field in keys:
            if field not in result and len(field.text) <= min(budget, 12000):
                pending.append(field)
                budget -= len(field.text)
        if pending and memory_available():
            fresh = run_local_fields(pending, target)
            with cache.lock:
                for field, value in fresh.items():
                    cache.remember(keys[field], value)
            result.update(fresh)
        return result
    finally:
        lock.release()


def translate_listings(listings, target, *, summary=False):
    """The canonical fields, source credits, application URLs, and export routes stay intact."""
    if target not in LANGUAGES or not listings:
        return listings
    display_fields = ("title", "salary_text") if summary else FIELDS
    originals = [{key: listing_field(row, key) for key in display_fields
                  if isinstance(row.get(key), str) and row[key].strip()} for row in listings]
    all_fields = dict.fromkeys(field for row in originals for field in row.values())
    parts, work = {}, {}
    for field in all_fields:
        pieces = reviewed_description_parts(field.text, field.source) if field.kind == "description" else None
        if pieces:
            parts[field] = pieces
            work.update(dict.fromkeys(field._replace(text=piece.strip()) for piece in pieces if piece.strip()))
        else:
            work[field] = None
    translated = {field: value for field in work if (value := fixed_translation(field, target)) is not None}
    reviewed = set(translated)
    pending = [field for field in work if field not in translated]
    cloud = translations_for(dict.fromkeys(field.text for field in pending), target)
    translated.update({field: cloud[field.text] for field in pending if field.text in cloud})
    translated.update(local_translations([field for field in pending if field not in translated], target))
    partial = {}
    for field, pieces in parts.items():
        output, complete = [], True
        for piece in pieces:
            text = piece.strip()
            value = translated.get(field._replace(text=text))
            if text and value is None:
                complete = False
            output.append(piece.replace(text, value, 1) if text and value is not None else piece)
        if complete:
            translated[field] = "".join(output)
        else:
            partial[field] = "".join(output)
    for row, source in zip(listings, originals):
        fields = {key: translated[field] for key, field in source.items()
                  if field in translated and translated[field] != field.text}
        missing = [key for key, field in source.items() if field not in translated]
        fields.update({key: partial[source[key]] for key in missing
                       if source[key] in partial and partial[source[key]] != source[key].text})
        row["translation"] = {"language": target, "fields": fields, "complete": not missing, "missing": missing,
                              "reviewed": bool(source) and all(field in reviewed for field in source.values())}
        for place in [row, *row.get("locations", [])]:
            if place.get("country"):
                place["country_code"] = country_code(place["country"])
    return listings
