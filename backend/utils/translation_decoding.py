"""Validate one native model leg, with bounded retries for identifiable decoder errors."""
import re
from utils.translation_constraints import TOKEN, decode_model_bytes
from utils.translation_text import TECHNICAL_CODE, fact_matches, plausible_output, same_wording

UNEXPECTED_MARK = re.compile(r"\[\s*(?:<0x2[Bb]>|\+)\s*\]")
LATIN_BOUNDARY = r"(?<![A-Za-z0-9_])(?:{})(?![A-Za-z0-9_])"
NUMERIC_REFERENCE = re.compile(r"(?<![\w./:–-])\d+(?:[:/–-]\d+)+(?![\w/:–-]|\.\d)")


def validated(raw, source, target):
    value = decode_model_bytes(raw, source, target)
    if not value or (UNEXPECTED_MARK.search(value) and not UNEXPECTED_MARK.search(source)):
        return None
    if same_wording(source, value) or not plausible_output(source, value, target):
        return None
    return value


def substitute_pattern(values):
    return re.compile(LATIN_BOUNDARY.format("|".join(map(re.escape, sorted(values, key=len, reverse=True)))))


RETRY_LITERAL_CODES = frozenset(("AWS", "CI/CD"))


def retry_codes(source):
    # Only retry explicitly reviewed whole protected tokens. Do not mask a
    # substring of a publisher URL or a longer word containing that spelling.
    protected = {}
    for match in fact_matches(source):
        if match[0] in RETRY_LITERAL_CODES:
            protected.setdefault(match[0], []).append(match.span())
    literals = [code for code, spans in protected.items()
                if [m.span() for m in substitute_pattern([code]).finditer(source)] == spans]
    return TECHNICAL_CODE.findall(source) + literals + NUMERIC_REFERENCE.findall(source)


def retry_spellings(engine, source, target, literals):
    # Retry names in their actual publisher spelling. Use unused markers for
    # technical codes, which a decoder may otherwise drop or invent an expansion for.
    mapping = {marker: spelling for marker, spelling in literals if marker in TOKEN.findall(source)}
    used = {int(token[3:]) for token in TOKEN.findall(source)}
    number = max(used, default=-1) + 1
    for code in dict.fromkeys(retry_codes(source)):
        mapping[code] = f"XQZ{number}"
        number += 1
    if not mapping or len(set(mapping.values())) != len(mapping) or any(v in source for v in mapping.values()):
        return None
    forward = substitute_pattern(mapping)
    actual = forward.findall(source)
    if not actual:
        return None
    prepared = forward.sub(lambda m: mapping[m[0]], source)
    candidate = validated(engine.translate_long(prepared), prepared, target)
    if candidate is None:
        return None
    inverse = {v: k for k, v in mapping.items()}
    reverse = substitute_pattern(inverse)
    if reverse.findall(candidate) != [mapping[s] for s in actual]:
        return None
    restored = reverse.sub(lambda m: inverse[m[0]], candidate)
    return validated(restored, source, target)


def retry_punctuation(engine, source, target):
    # An affected model can generate an unrelated "[+]" after a full stop.
    # Translate the sentence body again and supply its known final punctuation.
    # Never delete text from a candidate and then promote it as a translation.
    from fxtranslate import discovery
    output, cursor = [], 0
    for unit in discovery.segment_sentences(source.strip()):
        unit = unit.strip()
        start = source.find(unit, cursor)
        if not unit or start < cursor or source[cursor:start].strip():
            return None
        raw = engine.translate_long(unit)
        value = validated(raw, unit, target)
        if value is None and UNEXPECTED_MARK.search(raw) and unit.endswith((".", "。")) and not unit.endswith(".."):
            value = validated(engine.translate_long(unit[:-1]), unit[:-1], target)
            if value and value[-1:] not in (".", "。"):
                value += "。" if target in ("ja", "zh-Hans", "zh-Hant") else "."
        if value is None:
            return None
        output.extend((source[cursor:start], value))
        cursor = start + len(unit)
    if source[cursor:].strip():
        return None
    return validated("".join(output) + source[cursor:], source, target)


def translate_line(engine, source, target, literals=()):
    raw = engine.translate_long(source)
    if value := validated(raw, source, target):
        return value
    if literals or retry_codes(source):
        if value := retry_spellings(engine, source, target, literals):
            return value
    if UNEXPECTED_MARK.search(raw) and not UNEXPECTED_MARK.search(source):
        return retry_punctuation(engine, source, target)
    return None
