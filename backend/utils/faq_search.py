"""Small, private search over the FAQ: nothing typed is stored or logged.

Matching ignores case and accents (Vietnamese and Czech marks included), tolerates
one-letter typos in longer words, and matches Japanese and Chinese by substring.
"""
import re
import unicodedata

MAX_QUERY = 100
MAX_RESULTS = 8
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]")
_WORD = re.compile(r"[^\W_]+", re.UNICODE)
# Words that carry no meaning on their own in a question.
_STOP = {
    "en": "how do does did can could i my me a an the to of for in on is are what when where who why will with it be get",
    "vi": "tôi có không thế nào gì là được của cho và ở khi nào sao bao",
    "es": "como cómo puedo mi el la los las un una de del en es que qué para por y o se",
    "fr": "comment je mon ma mes le la les un une de des du en est que quoi pour et ou puis",
    "de": "wie kann ich mein meine der die das ein eine von in ist was wann wo für und oder",
    "cs": "jak mohu můj moje je co kdy kde pro a nebo se na v",
    "ms": "bagaimana saya boleh apa bila di ke dan atau untuk adakah yang",
}


def plain(text):
    return unicodedata.normalize("NFC", text.casefold())


def fold(text):
    """Lowercase and strip accents so 'thị thực' matches 'thi thuc' and 'Lebenslauf' matches 'lebenslauf'."""
    text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d").replace("ß", "ss"))
    return "".join(c for c in text if not unicodedata.combining(c))


def _close(a, b):
    """True when two words differ by one edit (two for long words)."""
    if abs(len(a) - len(b)) > 2:
        return False
    limit = 2 if min(len(a), len(b)) >= 8 else 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        if min(current) > limit:
            return False
        previous = current
    return previous[-1] <= limit


def tokens(query, language, marks=False):
    query = (plain if marks else fold)(query[:MAX_QUERY])
    if _CJK.search(query):
        # No spaces between words: compare overlapping character pairs instead.
        chars = re.sub(r"[\W_]+", "", query)
        return list(dict.fromkeys(chars[i:i + 2] for i in range(len(chars) - 1))) or ([chars] if chars else [])
    norm = plain if marks else fold
    stop = {norm(word) for word in _STOP.get(language, "").split()} | {norm(word) for word in _STOP["en"].split()}
    return [word for word in _WORD.findall(query) if len(word) >= 2 and word not in stop]


def _found(token, text, words, compounds=False):
    """2 for a whole word (or the start of a long word), 1 for a near miss (typo), 0 for none.

    Whole words keep short terms from matching inside others ("sah" in "masalah", "echt" in "Recht").
    A plural "s" or "es" still counts, so "fee" finds "fees". German joins nouns, so there a word of
    five or more letters also matches the end of a longer one ("visum" in "Arbeitsvisum").
    Japanese and Chinese have no spaces, so their character pairs match anywhere.
    """
    if _CJK.search(token):
        return 2 if token in text else 0
    if any(word == token or (len(token) >= 3 and word in (token + "s", token + "es"))
           or (len(token) >= 4 and word.startswith(token))
           or (compounds and len(token) >= 5 and word.endswith(token)) for word in words):
        return 2
    return int(len(token) >= 4 and any(_close(token, word) for word in words if abs(len(word) - len(token)) <= 2))


def search(sections, query, language):
    """Return up to MAX_RESULTS (section, item) pairs, best first. Empty when nothing useful matches."""
    query = query or ""
    # Keep accents when the person typed them: toneless Vietnamese "chong" would match both
    # chồng (husband) and chống (against). Without accents typed, match without them.
    marks = plain(query) != fold(query)
    norm = plain if marks else fold
    wanted = tokens(query, language, marks)
    if not wanted:
        return []
    scored = []
    for order, (section, item) in enumerate((s, i) for s in sections for i in s["items"]):
        question = norm(item["q"][language])
        extra = norm(" ".join(item.get("terms", {}).get(language, [])))
        answer = norm(item["a"][language] + " " + section["title"][language])
        fields = [(question, 3), (extra, 3), (answer, 1)]
        score = matched = 0
        for token in wanted:
            best = max(weight * _found(token, text, _WORD.findall(text), language == "de") for text, weight in fields)
            score += best
            matched += best > 0
        # Most of what was typed must appear somewhere.
        if matched and matched * 2 >= len(wanted):
            scored.append((-score, -matched, order, section, item))
    scored.sort(key=lambda row: row[:3])
    return [(section, item) for *_, section, item in scored[:MAX_RESULTS]]
