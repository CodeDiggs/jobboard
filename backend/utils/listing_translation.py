"""On-demand translations of the display fields of already-visible listings."""
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, OrderedDict, deque
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
from hashlib import sha256
from html import escape
from pathlib import Path
from threading import Condition, Lock
from time import monotonic

import requests
from bs4 import BeautifulSoup
from flask import current_app, has_app_context

from utils.countries import country_code
from utils import memory_turns, translation_progress
from utils.offline_translation import CHILD_ADDRESS_LIMIT
from utils.translation_constraints import constrained_text, source_domain
from utils.employment_terms import qualified_title
from utils.published_fields import VISA_SENTENCES, employer_passage, reviewed_description_parts
from utils.qualification_terms import STRENGTH, qualification, qualification_sentences
from utils.site_language import CATALOGS, LANGUAGES, match_language
from utils.specialist_terms import specialist_sentences
from utils.swedish_assignments import location_label
from utils.translation_text import (BARE_WEB_PATH, fact_counts, fact_matches, facts_preserved, fixed_translation, listing_field,
                                    plausible_output, qualifier_name_preserved, same_wording, swedish_title_qualifier)

TRANSLATE_URL = "https://api.cognitive.microsofttranslator.com/translate"
FIELDS = ("title", "description", "salary_text", "visa_type")
MAX_CHARS = 45000  # Includes the markup, below the 50,000-character provider limit.
CACHE_TTL = 3600
LOCAL_BATCH_FIELDS = 32
LOCAL_DETAIL_FIELDS = 64
LOCAL_BATCH_CHARS = 24000
LOCAL_ATTEMPT_HISTORY = 4096
LOCAL_WORK_SECONDS = 30
LOCAL_BROWSE_WAIT_SECONDS = 5
# Split long paragraphs at complete sentences. Leave punctuation, paragraph breaks,
# qualifications and untranslatable sentences in the original text.
SENTENCE_END = re.compile(r"(?:[.!?](?=\s|$)|[。！？])")
CJK = re.compile(r"[\u3400-\u9fff\u3040-\u30ff]")
# Keep dense CJK units under the local model's existing limit when a real
# sentence boundary exists; never cut a sentence merely to fit a budget.
def cjk_count(text):
    return sum(1 for _ in CJK.finditer(text))


def mixed_language_sentences(line):
    """Isolate language changes and the facts in longer multi-sentence passages."""
    if len(line) > 12000 or not re.search(r"[.!?]\s+\S|[。！？]\s*\S", line):
        return []
    from fast_langdetect import detect
    from fxtranslate import discovery

    sentences = discovery.segment_sentences(line.strip())
    languages, pieces, end = set(), [], 0
    for sentence in sentences:
        sentence = sentence.strip()
        start = line.find(sentence, end)
        if not sentence or start < end or line[end:start].strip():
            return []
        pieces.append(line[end:start + len(sentence)])
        end = start + len(sentence)
        if len(languages) < 2 and (len(re.findall(r"[^\W\d_]+", sentence)) >= 3 or cjk_count(sentence) >= 8):
            guesses = detect(sentence[:1500], model="lite", k=1)
            if guesses and guesses[0]["score"] >= 0.70:
                languages.add(guesses[0]["lang"])
    # When one numeric range or reference is rejected, other complete sentences
    # in the same employer paragraph can still be translated and cached independently.
    separate_facts = len(line.strip()) >= 220 and (
        any(c.isdigit() for c in line) or BARE_WEB_PATH.search(line) or '(IFO)' in line)
    if (len(languages) < 2 and not separate_facts) or line[end:].strip():
        return []
    pieces[-1] += line[end:]
    return pieces if len(pieces) > 1 else []


def bounded_description_pieces(line):
    if len(line.strip()) <= 480 and cjk_count(line) <= 150:
        return [line]
    pieces, start = [], 0
    for stop in SENTENCE_END.finditer(line):
        part = line[start:stop.end()]
        # CJK punctuation is a reliable boundary even in a compact sentence.
        if stop.group() in "。！？" or len(part) >= 150:
            pieces.append(part)
            start = stop.end()
    if start < len(line):
        pieces.append(line[start:])
    return pieces or [line]
# Shared with installed-browser translation. Only match explicit pay-period wording;
# neither a missing unit nor an unfamiliar unit authorizes inventing a new one.
PAY_PERIOD_WORD = json.loads((CATALOGS / "listingCodes.json").read_text(encoding="utf-8"))["latinWord"]
PAY_PERIOD_PATTERNS = {
    period: re.compile(rf"(?<![{PAY_PERIOD_WORD}])(?:{patterns['latin']})(?![{PAY_PERIOD_WORD}])|(?:{patterns['other']})", re.I)
    for period, patterns in json.loads((CATALOGS / "payPeriods.json").read_text(encoding="utf-8")).items()
}


def pay_period_sequence(text):
    from unicodedata import normalize
    text = normalize("NFC", text)
    # Longest match wins where a specific pay phrase overlaps a shorter one.
    matches = sorted((match.start(), -len(match[0]), period)
                     for period, pattern in PAY_PERIOD_PATTERNS.items()
                     for match in pattern.finditer(text))
    result, end = [], -1
    for start, negative_length, period in matches:
        if start >= end:
            result.append(period)
            end = start - negative_length
    return tuple(result)


def pay_periods(text):
    return set(pay_period_sequence(text))


def pay_clause_signatures(text):
    # Semicolon, line break and pipe are explicit boundaries; a slash can
    # belong to an hourly rate and a comma to a formatted amount.
    result = []
    for clause in re.split(r"[;；\r\n|]+", text):
        periods = pay_period_sequence(clause)
        numbers = tuple(re.findall(r"\d+", clause))
        if numbers:
            # An amount with no stated period is itself significant. Retain
            # that empty period set instead of dropping the clause.
            result.append((numbers, tuple(dict.fromkeys(periods))))
    return result


def pay_period_preserved(source, value):
    original, translated = pay_period_sequence(source), pay_period_sequence(value)
    if set(original) != set(translated):
        return False
    # Facts are also checked by the providers. Equal sets alone cannot
    # distinguish a period moved between two explicitly separated amounts.
    # Multiple occurrences of the same unit within a single clause are fine.
    if len(set(original)) > 1 and original != translated:
        return False
    if not original:
        return True
    clauses = pay_clause_signatures(source)
    return len(clauses) < 2 or clauses == pay_clause_signatures(value)


def description_units(field, target):
    domain = source_domain(field.text)
    blocks = reviewed_description_parts(field.text, field.source) or [field.text]
    pieces = []
    for block in blocks:
        for line in block.splitlines(keepends=True):
            if line.strip() in VISA_SENTENCES or employer_passage(line, target, field.source, field.employer) is not None:
                pieces.append(line)
                continue
            if sentences := qualification_sentences(line) or specialist_sentences(line, target):
                pieces.extend(sentences)
                continue
            # An English paragraph can contain a Swedish requirement, or vice versa.
            # Every language is routed separately without changing the publisher text.
            try:
                sentences = mixed_language_sentences(line)
            except (ImportError, OSError, RuntimeError, ValueError):
                sentences = []
            for sentence in sentences or [line]:
                pieces.extend(bounded_description_pieces(sentence))
    context = next((p.strip()[:400] for p in pieces if len(p.strip()) >= 100), "")
    result = []
    for piece in pieces:
        text = piece.strip()
        nearby = context if len(text) < 100 else ""
        unit = field._replace(text=text, context=nearby, domain=domain) if text else None
        claim = qualification(text)
        if unit and claim and claim.item and fixed_translation(unit, target) is None:
            # A provider can translate the subject without rewriting whether it is required.
            before, after = claim.frame(target)
            leading = piece[:len(piece) - len(piece.lstrip())]
            trailing = piece[len(piece.rstrip()):]
            result.extend(((leading + before, None),
                           (claim.item, unit._replace(kind="qualification_subject", text=claim.item, language=claim.language)),
                           (after + trailing, None)))
        else:
            result.append((piece, unit))
        if len(text) >= 100:
            context = text[:400]
    return result if sum(bool(part.strip()) for part, _ in result) > 1 else []


def assemble_description(units, translated, target):
    output, remaining, subject_languages = [], [], {}
    position = 0
    previous_source = previous_changed = None
    for piece, unit in units:
        original_piece = piece
        changed = unit is not None and unit in translated and translated[unit] != unit.text
        if unit is not None and unit in translated:
            piece = piece.replace(unit.text, translated[unit], 1)
        # A CJK source can join sentences without spaces. In a Latin-script
        # rendering, add a readable separator at a split sentence boundary,
        # but never alter untouched adjacent original passages or ranges.
        if (target not in ("ja", "zh-Hans", "zh-Hant") and previous_source
                and previous_source[-1:] in "。！？" and original_piece
                and not original_piece[0].isspace() and (previous_changed or changed)
                and output[-1] and not output[-1][-1].isspace()
                and piece and not piece[0].isspace()):
            output.append(" ")
            position += 1
        if unit is not None:
            if unit not in translated:
                start = position + len(piece) - len(piece.lstrip())
                remaining.append((start, start + len(unit.text)))
                if unit.kind == "qualification_subject":
                    subject_languages[start] = unit.language
        output.append(piece)
        position += len(piece)
        previous_source, previous_changed = original_piece, changed
    return "".join(output), remaining, subject_languages


def safe_fragment_output(field, value, target):
    if field.kind == "salary_text":
        return pay_period_preserved(field.text, value)
    if field.kind not in ("qualification_subject", "title_qualifier"):
        return True
    return (bool(value.strip()) and not STRENGTH[target].search(value) and plausible_output(field.text, value, target)
            and (field.language == target or not same_wording(field.text, value))
            and (field.kind != "title_qualifier" or qualifier_name_preserved(field.text, value)))


def protected_html(text):
    parts, start = [], 0
    for match in fact_matches(text):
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
            if Counter(node.get_text() for node in html.select(".notranslate")) != fact_counts(source):
                continue
            for br in html.find_all("br"):
                br.replace_with("\n")
            value = html.get_text().strip()
            detected = detection.get("language") if isinstance(detection, dict) else None
            if same_wording(source, value):
                if not isinstance(detected, str) or match_language(detected) != target:
                    continue
                value = source
            if value and plausible_output(source, value, target):
                result[source] = value
                break
    return result


@dataclass
class TranslationCache:
    # Per-language locks keep requests for unrelated languages independent.
    entries: OrderedDict = field(default_factory=OrderedDict)
    lock: Lock = field(default_factory=Lock)
    # Keep network work separate from the short cache lock. A busy provider
    # must not hide already accepted translations from concurrent requests.
    fetch_lock: Lock = field(default_factory=Lock)
    attempts: OrderedDict = field(default_factory=OrderedDict)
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
        self.attempts.pop(key, None)
        weight = len(value.encode("utf-8"))
        if key in self.entries:
            self.size -= self.entries.pop(key)[2]
        self.entries[key] = (monotonic(), value, weight)
        self.size += weight
        while self.size > 1_000_000 or len(self.entries) > 2048:
            self.size -= self.entries.popitem(last=False)[1][2]

    def choose_local_batch(self, keys, resolved, field_limit):
        # First give never-attempted fields a chance, then rotate older
        # unresolved work. A rejected result or timed-out child is not a
        # translation and must never be inserted in the result cache.
        order = {key: index for index, key in enumerate(self.attempts)}
        pending = sorted((field for field in keys if field not in resolved),
                         key=lambda field: (keys[field] in order, order.get(keys[field], -1)))
        budget, batch = LOCAL_BATCH_CHARS, []
        for field in pending:
            if len(batch) >= field_limit:
                break
            if len(field.text) <= min(budget, 12000):
                batch.append(field)
                budget -= len(field.text)
        return batch

    def record_local_attempt(self, keys):
        for key in keys:
            self.attempts[key] = None
            self.attempts.move_to_end(key)
        while len(self.attempts) > LOCAL_ATTEMPT_HISTORY:
            self.attempts.popitem(last=False)


def translations_for(texts, target):
    if not current_app.config.get("TRANSLATOR_KEY") or not texts:
        return {}
    caches = current_app.extensions.setdefault("listing_translations", {})
    cache = caches.setdefault(target, TranslationCache())
    keys = {text: sha256(text.encode()).digest() for text in texts}
    with cache.lock:
        result = cache.lookup(keys, CACHE_TTL)
        retry_at = cache.retry_at
    if len(result) == len(keys) or monotonic() < retry_at:
        return result
    # Concurrent requests for the same language share completed work, while
    # a timed-out waiter can still return its cached fields.
    if not cache.fetch_lock.acquire(timeout=7):
        with cache.lock:
            return cache.lookup(keys, CACHE_TTL)
    try:
        with cache.lock:
            result = cache.lookup(keys, CACHE_TTL)
            retry_at = cache.retry_at
        if len(result) == len(keys) or monotonic() < retry_at:
            return result
        split = {text: list(fragments(text)) for text in texts if text not in result}
        pieces = {}
        remaining = dict(split)
        for batch in batches(part.strip() for parts in split.values() for part in parts if part.strip()):
            try:
                pieces.update(fetch_batch(batch, target))
            except (requests.RequestException, ValueError):
                with cache.lock:
                    cache.retry_at = monotonic() + 30
                break
            # Publish completed translations after each successful batch,
            # not only after all the remote work has finished.
            complete = {}
            for text, parts in remaining.items():
                if all(not part.strip() or part.strip() in pieces for part in parts):
                    complete[text] = "".join(part.replace(part.strip(), pieces[part.strip()], 1) if part.strip() else part
                                             for part in parts)
            with cache.lock:
                for text, value in complete.items():
                    result[text] = value
                    cache.remember(keys[text], value)
                    del remaining[text]
        return result
    finally:
        cache.fetch_lock.release()


BACKEND = Path(__file__).resolve().parents[1]
MAX_SERVICE_RESPONSE = 1024**2


def memory_available(roots=(Path('/sys/fs/cgroup'), Path('/sys/fs/cgroup/memory'))):
    """True when the instance has room for a translation child at its own address-space limit.

    The child may use up to CHILD_ADDRESS_LIMIT (measured peak 204-211 MiB on a Chinese page).
    Starting it with only 160 MiB free let parent and child together exceed the 512 MiB
    instance on December 23, 2026, and the whole service restarted (IJB-SRE-0207).
    """
    # Account for reclaimable file cache on a small Linux web instance.
    for base, used, maximum, inactive in (
        (roots[0], 'memory.current', 'memory.max', 'inactive_file'),
        (roots[1], 'memory.usage_in_bytes', 'memory.limit_in_bytes', 'total_inactive_file'),
    ):
        try:
            limit = (base / maximum).read_text().strip()
            if limit == 'max':
                return True
            usage = int((base / used).read_text())
            stats = dict(line.split() for line in (base / 'memory.stat').read_text().splitlines())
            return int(limit) - usage + int(stats.get(inactive, 0)) >= CHILD_ADDRESS_LIMIT
        except (OSError, ValueError):
            continue
    # Without a readable limit, production skips local translation rather than risk
    # an out-of-memory restart. Development machines usually have no such limit.
    return current_app.config.get('JOBBOARD_ENV') != 'production'


def memory_report(roots=(Path('/sys/fs/cgroup'), Path('/sys/fs/cgroup/memory'))):
    """One line on what this process can read about its memory limit (IJB-SRE-0210)."""
    def read(path):
        try:
            return path.read_text().strip().split('\n')[0]
        except OSError:
            return 'unreadable'
    v2, v1 = roots
    if (v2 / 'memory.max').exists():
        return ('cgroup v2: memory.max={} memory.current={} memory.stat={} memory.oom.group={}'
                .format(read(v2 / 'memory.max'), read(v2 / 'memory.current'),
                        'readable' if read(v2 / 'memory.stat') != 'unreadable' else 'unreadable',
                        read(v2 / 'memory.oom.group')))
    if (v1 / 'memory.limit_in_bytes').exists():
        return ('cgroup v1: memory.limit_in_bytes={} memory.usage_in_bytes={} memory.stat={} memory.oom.group=n/a'
                .format(read(v1 / 'memory.limit_in_bytes'), read(v1 / 'memory.usage_in_bytes'),
                        'readable' if read(v1 / 'memory.stat') != 'unreadable' else 'unreadable'))
    return 'no cgroup memory files found; local translation is off in production'


MEMORY_SPLIT = {
    # cgroup v2 memory.stat keys, then cgroup v1 (hierarchical totals).
    'v2': ('memory.current', 'memory.max', {'anon': 'anon', 'file': 'file', 'active_file': 'active_file',
                                            'inactive_file': 'inactive_file', 'shmem': 'shmem'}),
    'v1': ('memory.usage_in_bytes', 'memory.limit_in_bytes', {'anon': 'total_rss', 'file': 'total_cache',
                                                              'active_file': 'total_active_file',
                                                              'inactive_file': 'total_inactive_file', 'shmem': 'total_shmem'}),
}


def memory_split(roots=(Path('/sys/fs/cgroup'), Path('/sys/fs/cgroup/memory'))):
    """The instance's memory use split into process memory and file cache, in MiB (IJB-SRE-0218).

    The hosting graph and memory.current include the kernel's cache of files read from
    the attached disk, such as the SQLite database. The kernel hands that cache back
    under pressure instead of ending the service, so it should be read apart from the
    process memory (anon) that can. None when no cgroup memory files are readable.
    """
    for base, version in zip(roots, ('v2', 'v1')):
        used, maximum, keys = MEMORY_SPLIT[version]
        try:
            stats = dict(line.split()[:2] for line in (base / 'memory.stat').read_text().splitlines())
            split = {'used': int((base / used).read_text()) >> 20}
            limit = (base / maximum).read_text().strip()
            split['limit'] = None if limit == 'max' or int(limit) >= 1 << 60 else int(limit) >> 20
            split.update({name: int(stats.get(key, 0)) >> 20 for name, key in keys.items()})
            return split
        except (OSError, ValueError):
            continue
    return None


def memory_split_line(split):
    return ('used {used} MiB of {limit} MiB: process memory {anon} MiB, file cache {file} MiB '
            '(active {active_file}, inactive {inactive_file}), shared {shmem} MiB').format(**split)


def local_cache_key(field):
    return sha256(json.dumps(field, ensure_ascii=False).encode()).digest()


def run_local_fields(fields, target, *, timeout):
    store = current_app.config.get('TRANSLATION_MODEL_DIR') or str(Path(tempfile.gettempdir()) / 'ijoboard-translation-v1')
    # Only share the English step for unmodified, contact-free public descriptions.
    # Each reader still runs the destination model and its original-field checks.
    pivot_keys = {i: local_cache_key(f) for i, f in enumerate(fields)
                  if f.kind == 'description' and not f.detection_text and not f.literal_slots
                  and translation_progress.eligible(f)}
    pivot_cache = current_app.extensions.setdefault('local_english_pivots', TranslationCache())
    with pivot_cache.lock:
        known = pivot_cache.lookup(pivot_keys, CACHE_TTL)
    payload = {'fields': fields, 'target': target, 'pivots': {i: known.get(i) for i in pivot_keys}}
    if translation_service():
        output = remote_fields(payload, timeout)
    else:
        output = child_fields(payload, store, timeout)
        if output is None:
            return {}
    return read_child_output(fields, output, pivot_keys, pivot_cache)


def translation_service():
    """The private translation service's address, when it and its token are configured."""
    url, token = current_app.config.get('TRANSLATION_SERVICE_URL'), current_app.config.get('TRANSLATION_SERVICE_TOKEN')
    return url if url and token else None


def remote_fields(payload, timeout):
    # Any failure leaves the original text on screen, exactly as when memory is short today.
    try:
        response = requests.post(translation_service() + '/translate', data=json.dumps(payload).encode(),
                                 headers={'Authorization': 'Bearer ' + current_app.config['TRANSLATION_SERVICE_TOKEN'],
                                          'Content-Type': 'application/json'},
                                 timeout=(2, timeout + 5))
    except requests.RequestException as error:
        current_app.logger.warning('Translation service unavailable (%s)', type(error).__name__)
        return b''
    if response.status_code != 200:
        if response.status_code != 503:  # 503 only means another batch is running.
            current_app.logger.warning('Translation service answered %d', response.status_code)
        return b''
    if len(response.content) > MAX_SERVICE_RESPONSE:
        current_app.logger.warning('Translation service answer was too large')
        return b''
    return response.content


def child_fields(payload, store, timeout):
    try:
        process = subprocess.run([sys.executable, '-m', 'utils.offline_translation', store], cwd=BACKEND,
                                 env={**os.environ, 'MALLOC_ARENA_MAX': '1', 'PYTHONDONTWRITEBYTECODE': '1'},
                                 input=json.dumps(payload).encode(),
                                 stdout=subprocess.PIPE, timeout=timeout, check=False)
        output = process.stdout
        if process.returncode:
            current_app.logger.warning('Local listing translation exited with status %d', process.returncode)
    except subprocess.TimeoutExpired as error:
        output = error.stdout or b''  # Already completed fields can still be displayed.
        current_app.logger.warning('Local listing translation reached its time budget')
    except OSError:
        return None
    return output


def read_child_output(fields, output, pivot_keys, pivot_cache):
    result = {}
    fresh_pivots = {}
    for line in output.splitlines():
        try:
            index, value, *tag = json.loads(line)
            if type(index) is not int or not 0 <= index < len(fields) or not isinstance(value, str) or not value:
                continue
            if not tag:
                result[fields[index]] = value
            elif (tag == ['pivot'] and index in pivot_keys and len(value.encode()) <= translation_progress.MAX_VALUE_BYTES
                  and not translation_progress.CONTACT.search(value) and not same_wording(fields[index].text, value)
                  and plausible_output(fields[index].text, value, 'en')):
                fresh_pivots[pivot_keys[index]] = value
        except (ValueError, TypeError, UnicodeError):
            continue
    with pivot_cache.lock:
        for key, value in fresh_pivots.items():
            pivot_cache.remember(key, value)
    return result


class LocalTranslationQueue:
    """Share the single model process in arrival order, within each reader's budget."""
    def __init__(self):
        self.tickets = deque()
        self.changed = Condition()

    @contextmanager
    def turn(self, timeout):
        ticket = object()
        with self.changed:
            self.tickets.append(ticket)
        try:
            with self.changed:
                ready = self.changed.wait_for(lambda: self.tickets[0] is ticket, timeout)
            yield ready
        finally:
            with self.changed:
                self.tickets.remove(ticket)
                self.changed.notify_all()


def local_translations(fields, target, *, detail=False):
    if not fields or not current_app.config['LOCAL_TRANSLATION_ENABLED']:
        return {}
    caches = current_app.extensions.setdefault('local_listing_translations', {})
    cache = caches.setdefault(target, TranslationCache())
    keys = {field: local_cache_key(field) for field in fields}
    with cache.lock:
        result = cache.lookup(keys)
    if len(result) == len(keys):
        return result
    # Waiting does not translate any text. Bound admission and inference
    # separately so a cold detail that gets its turn can finish the same work
    # as an isolated reader. Directory reads still give up their place early.
    queue = current_app.extensions.setdefault('local_translation_queue', LocalTranslationQueue())
    wait = LOCAL_WORK_SECONDS if detail else LOCAL_BROWSE_WAIT_SECONDS
    with queue.turn(wait) as ready:
        with cache.lock:
            result = cache.lookup(keys)
            if not ready or len(result) == len(keys):
                return result
            pending = cache.choose_local_batch(keys, result, LOCAL_DETAIL_FIELDS if detail else LOCAL_BATCH_FIELDS)
        # The private service holds the model in its own memory, so the website's memory checks
        # apply only to a child started here.
        remote = translation_service() is not None
        with (nullcontext(True) if remote else memory_turns.TURNS.translation_child()) as allowed:
            if not (pending and allowed and (remote or memory_available())):
                return result
            with cache.lock:
                # If the child stops before yielding any result, a batch
                # smaller than the field cap must still change retry order.
                # Advance past the first quarter instead of pinning the same
                # expensive passage to the front of every retry.
                advance = max(1, len(pending) // 4)
                retry_order = pending[advance:] + pending[:advance]
                cache.record_local_attempt(keys[field] for field in retry_order)
            fresh = {field: value for field, value in run_local_fields(pending, target, timeout=LOCAL_WORK_SECONDS).items()
                     if safe_fragment_output(field, value, target)}
            with cache.lock:
                for field, value in fresh.items():
                    cache.remember(keys[field], value)
            result.update(fresh)
        return result


def machine_translations(fields, target, *, detail=False, reviewed=None):
    plans, inputs, accepted = {}, {}, {}
    for field in fields:
        plan = constrained_text(field, target)
        if plan is None:
            inputs[field] = field
        elif plan.entirely_known:
            accepted[field] = plan.restore(plan.text)
            if reviewed is not None:
                reviewed.add(field)
        else:
            plans[field] = plan
            inputs[field] = field._replace(text=plan.text, language=plan.language, detection_text=field.text,
                                           literal_slots=plan.literal_slots)

    def accept(field, provider_input, value):
        if not value or not safe_fragment_output(provider_input, value, target):
            return False
        if field in plans:
            if not plausible_output(provider_input.text, value, target):
                return False
            value = plans[field].restore(value)
        if not value or not safe_fragment_output(field, value, target):
            return False
        accepted[field] = value
        return True

    cloud = translations_for(dict.fromkeys(item.text for item in inputs.values()), target)
    unresolved = {field: item for field, item in inputs.items() if not accept(field, item, cloud.get(item.text))}
    pending = list(dict.fromkeys(unresolved.values()))
    # A single detail can contain dozens of short lines. Keep the directory cap
    # and the same character, memory and execution budgets on both routes.
    local = local_translations(pending, target, detail=detail)
    for field, item in unresolved.items():
        accept(field, item, local.get(item))
    return accepted


def translate_listings(listings, target, *, summary=False, title_descriptions=None):
    """The canonical fields, source credits, application URLs, and export routes stay intact."""
    if target not in LANGUAGES or not listings:
        return listings
    display_fields = ("title", "salary_text") if summary else FIELDS
    descriptions = title_descriptions or {}
    originals = [{key: listing_field(row, key, title_description=descriptions.get(row.get('id'))) for key in display_fields
                  if isinstance(row.get(key), str) and row[key].strip()} for row in listings]
    all_fields = dict.fromkeys(field for row in originals for field in row.values())
    parts, titles, work = {}, {}, {}
    for field in all_fields:
        # Unknown occupations may still have unambiguous, delimited employment terms.
        if field.kind == "title" and (plan := qualified_title(field.text, field.source)):
            if plan.separated and fixed_translation(field, target) is None:
                role = field._replace(text=plan.role)
                titles[field] = (plan, role)
                work[role] = None
                continue
        # Official multi-line announcements have a single exact rendering.
        if field.kind == "description" and fixed_translation(field, target) is None:
            units = description_units(field, target)
            if units:
                parts[field] = units
                work.update(dict.fromkeys(unit for _, unit in units if unit is not None))
                continue
        work[field] = None
    translated = {field: value for field in work if (value := fixed_translation(field, target)) is not None}
    reviewed = set(translated)
    qualifiers, published_names = {}, {}
    for field in work:
        if field.kind == "title" and field not in reviewed and (prefix := swedish_title_qualifier(field, target)):
            if prefix.workplace:
                # A capitalized name may refer to a client, town or department.
                # Keep the published name until independently identified.
                location = location_label(prefix.workplace, target, localize_country_suffix=True)
                published_names[field] = prefix.with_ending(location, target)
                continue
            tail = field._replace(kind="title_qualifier", text=prefix.detail, language="sv")
            qualifiers[field] = (prefix, tail)
    # The same batch can still supply a faithful translation of the complete title.
    work.update(dict.fromkeys(tail for _, tail in qualifiers.values()))
    pending = [field for field in work if field not in translated and field not in published_names]
    if has_app_context() and not current_app.config.get("MACHINE_TRANSLATED_TITLES", True):
        # A title without reviewed wording keeps its published text.
        pending = [field for field in pending if field.kind not in ("title", "title_qualifier")]
    if has_app_context() and not current_app.config.get("MACHINE_TRANSLATED_DESCRIPTIONS", True):
        # Description lines without reviewed wording keep the published text.
        pending = [field for field in pending if field.kind not in ("description", "qualification_subject")]
    if has_app_context() and not current_app.config.get("MACHINE_TRANSLATED_PAY_AND_VISA", True):
        # Pay and visa text without a reviewed rule keeps the published wording.
        pending = [field for field in pending if field.kind not in ("salary_text", "visa_type")]
    cache_path = current_app.config.get("PUBLIC_TRANSLATION_CACHE_PATH") if pending and has_app_context() else None
    durable = {field: value for field, value in translation_progress.load(cache_path, pending, target).items()
               if plausible_output(field.text, value, target) and safe_fragment_output(field, value, target)}
    translated.update(durable)
    pending = [field for field in pending if field not in durable]
    accepted = machine_translations(pending, target, detail=not summary and len(listings) == 1, reviewed=reviewed)
    translated.update(accepted)
    if cache_path:
        translation_progress.save(cache_path, {field: value for field, value in accepted.items()
            if field not in reviewed and translation_progress.eligible(field) and plausible_output(field.text, value, target)}, target)
    partial, original_ranges, title_ranges = published_names.copy(), {}, {}
    title_qualifier_languages = {}
    for field, (prefix, tail) in qualifiers.items():
        if tail in translated and target == 'vi' and tail.text[:5].casefold() == 'till ':
            # "Svetsare till laxfabrik" is a welder for a salmon plant. In
            # Vietnamese a leading "đến" reads as travelling there (see #193).
            translated[tail] = re.sub(r'^\s*đến\s+', 'làm việc tại ', translated[tail])
        if tail in translated:
            value = prefix.display(translated[tail])
            if facts_preserved(field.text, value):
                translated[field] = value
                continue
        whole = translated.get(field)
        if (whole and not any(same_wording(text, whole) for text in (field.text, prefix.role, prefix.heading))
                and plausible_output(field.text, whole, target) and qualifier_name_preserved(prefix.detail, whole)):
            continue
        translated.pop(field, None)
        partial[field] = prefix.display(prefix.detail)
        start = len(prefix.heading) + len(" · ")
        title_ranges[field] = (start, start + len(prefix.detail))
        title_qualifier_languages[field] = tail.language
    for field, (plan, role) in titles.items():
        if role in translated:
            value = plan.render(field.text, translated[role], target)
            if facts_preserved(field.text, value):
                translated[field] = value
                if role in reviewed:
                    reviewed.add(field)
                continue
        # Keep the readable conditions when the occupation needs another translation attempt.
        role_display = partial.get(role, role.text)
        display = plan.render(field.text, role_display, target)
        start = plan.role_start if display == field.text else display.index(role_display)
        partial[field] = display
        if role in published_names:
            continue
        if role in title_qualifier_languages:
            left, right = title_ranges[role]
            title_ranges[field] = (start + left, start + right)
            title_qualifier_languages[field] = title_qualifier_languages[role]
        else:
            title_ranges[field] = (start, start + len(role.text))
    subject_languages = {}
    for field, units in parts.items():
        output, remaining, languages = assemble_description(units, translated, target)
        if languages:
            subject_languages[field] = languages
        if remaining:
            partial[field] = output
            original_ranges[field] = remaining
        else:
            translated[field] = output
            if all(unit is None or unit in reviewed for _, unit in units):
                reviewed.add(field)
    for row, source in zip(listings, originals):
        fields = {key: translated[field] for key, field in source.items()
                  if field in translated and translated[field] != field.text}
        missing = [key for key, field in source.items() if field not in translated]
        fields.update({key: partial[source[key]] for key in missing
                       if source[key] in partial and partial[source[key]] != source[key].text})
        row["translation"] = {"language": target, "revision": translation_progress.revision(),
                              "fields": fields, "complete": not missing, "missing": missing,
                              "reviewed": bool(source) and all(field in reviewed for field in source.values())}
        if source.get("description") in original_ranges:
            # Unicode code-point offsets into the displayed description (or its original).
            row["translation"]["original_description_ranges"] = original_ranges[source["description"]]
        if source.get("description") in subject_languages:
            row["translation"]["qualification_subject_languages"] = subject_languages[source["description"]]
        if source.get("title") in title_ranges:
            row["translation"]["original_title_range"] = title_ranges[source["title"]]
        if source.get("title") in title_qualifier_languages:
            row["translation"]["original_title_qualifier_language"] = title_qualifier_languages[source["title"]]
        for place in [row, *row.get("locations", [])]:
            if place.get("country"):
                place["country_code"] = country_code(place["country"])
    return listings
