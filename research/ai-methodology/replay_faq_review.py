"""Replay the label comparison for Jobboard PR 302 using pinned files only.

Research artifact for jobboard-methodology, IJB-METHOD-0071.
From a Jobboard checkout containing both commits, run with Python 3 and Jinja2.
For offline materializations use --snapshot-root DIR with DIR/<commit>/<path>.
No app, network, account, browser or service is started.
"""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment


BEFORE = "10306ccfb305b446cdc7531bb91b96cf07fe67d0"
AFTER = "57ae3014588d2f48e5f31f13979b7ee6a44000fe"
TEMPLATE = "backend/app/templates/faq.html"
DATA = "backend/data/faq.json"
CATALOG = "jobboard-frontend/src/i18n/"
DESTINATIONS = {
    "visa": "/boards/visas",
    "updates": "/boards/visas/updates",
    "account": "/?view=account",
    "employers": "/?view=employer",
    "terms": "/terms",
}
TERMS = {"cs", "ms", "ja"}
# Verify the FAQ data at each revision and the common template.
DATA_BLOBS = {BEFORE: "816165933775caea1381479d43ca17e933d10d2a", AFTER: "781eecfb6a96c1001e3862173172ac315605b5ae"}
TEMPLATE_BLOB = "d00fc9917b6d35d8d0ad20a45f68a07069864761"

# The comparison uses these fixed head-side catalogs for both renders.
CATALOG_BLOBS = {
    "jobboard-frontend/src/i18n/languages.json": "a4cb4679dc1d019b55023beedb9657dcacb3f410",
    "jobboard-frontend/src/i18n/visa_ui.json": "df2f322c44aa382242e7bd1820fa23998a641af7",
    "jobboard-frontend/src/i18n/messages/vi.json": "14bad0f0ce65e7a72a9b8ab710c1647cdd624de6",
    "jobboard-frontend/src/i18n/messages/es.json": "57763ec4c2891bf7949bd9937a1327b74cf07fa1",
    "jobboard-frontend/src/i18n/messages/fr.json": "429cfa0a177f2530e9b3f5fc806223c3ff3f2a77",
    "jobboard-frontend/src/i18n/messages/de.json": "9f598ba1bb993fd0b5657ca92a445bf3f3da09d0",
    "jobboard-frontend/src/i18n/messages/cs.json": "5d8ef6df2a2ba41afd0cea5b47a223e5fc69fcba",
    "jobboard-frontend/src/i18n/messages/ms.json": "29f92f25e1e9372412138caba58bf382bd5e093c",
    "jobboard-frontend/src/i18n/messages/ja.json": "6e33c1a16039b005813a66b5fc5e92a35a87374f",
    "jobboard-frontend/src/i18n/messages/zh-Hans.json": "175fa0227d66e0265819af8f517d3d7d1753e919",
    "jobboard-frontend/src/i18n/messages/zh-Hant.json": "e62ef067d2131f1d1fd6067ace985178edcc2c99",
    "backend/data/visitor_terms/2026-12-08/cs.json": "0745edb21df6f1e0f98b0b8a5aa8b98ef3dd0ebe",
    "backend/data/visitor_terms/2026-12-08/ms.json": "e30495fcc99ac7e1c991e2381f368edd86e50a93",
    "backend/data/visitor_terms/2026-12-08/ja.json": "9dea13e87147b2c820824de781588b5ad1ac3134",
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(root, rev, path, blob=None):
    if root is None:
        raw = subprocess.check_output(["git", "cat-file", "blob", rev + ":" + path])
    else:
        raw = (root / rev / path).read_bytes()
    expected = blob if blob is not None else CATALOG_BLOBS[path]
    actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    check(actual == expected, f"Unexpected input for {rev} {path}")
    return raw.decode("utf-8")


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.href = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs)["href"]
            self.parts = []

    def handle_data(self, data):
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            self.rows.append((self.href, "".join(self.parts).strip()))
            self.href = None


def compare(root):
    before, after = [json.loads(read(root, rev, DATA, DATA_BLOBS[rev]))
                     for rev in (BEFORE, AFTER)]
    check(before["sections"] == after["sections"], "Question or answer data changed")
    check(before["fallbacks"] == after["fallbacks"] == {}, "Unexpected fallback")
    templates = [read(root, rev, TEMPLATE, TEMPLATE_BLOB) for rev in (BEFORE, AFTER)]
    check(templates[0] == templates[1], "Template changed")
    env = SandboxedEnvironment(autoescape=True, undefined=StrictUndefined)
    template = env.from_string(templates[0])

    def catalog(name):
        return json.loads(read(root, AFTER, CATALOG + name + ".json"))

    languages = catalog("languages")
    visa = catalog("visa_ui")
    check(set(before["ui"]) == set(after["ui"]) == set(languages), "Locale mismatch")
    items = [q for section in after["sections"] for q in section["items"]]
    check(len({item["id"] for item in items}) == len(items), "Duplicate item")
    counts = Counter()
    edits = []
    retained = []
    for lang in languages:
        old, new = before["ui"][lang], after["ui"][lang]
        check(old["notice"] == new["notice"], f"Notice changed in {lang}")
        check(set(old) == set(new), f"UI keys changed in {lang}")
        for item in items:
            check(all(item[key][lang].strip() for key in ("q", "a")), item["id"])
            counts["pairs"] += 1
        messages = {} if lang == "en" else catalog("messages/" + lang)

        def label(key, **values):
            return (key if lang == "en" else messages[key]).format(**values)

        def anchors(ui):
            html = template.render(language=lang, content_language=lang, title=ui["title"],
                                   ui=ui, fallback=None, sections=after["sections"],
                                   languages=languages, choice=lang, automatic="en", t=label,
                                   url_for=lambda route: "/fixture-language-form")
            parser = Anchors()
            parser.feed(html)
            parser.close()
            return parser.rows

        src, dst = anchors(old), anchors(new)
        check([u for u, _ in src] == [u for u, _ in dst], f"Link targets changed in {lang}")
        counts["anchors"] += len(dst)
        expected = {"visa": visa[lang]["directory"], "updates": visa[lang]["updates"],
                    "account": label("My account"), "employers": label("For employers"),
                    "terms": label("Usage terms")}
        changed = {k for k in old if old[k] != new[k]}
        check(changed <= set(expected), f"Unexpected UI edit in {lang}")
        for key, url in DESTINATIONS.items():
            left = [text for u, text in src if u == url]
            right = [text for u, text in dst if u == url]
            check(left and set(left) == {old[key]} and set(right) == {new[key]}, (lang, key))
            counts["shared_anchors"] += len(right)
            counts["comparisons"] += 1
            if old[key] != expected[key]:
                counts["prior_differences"] += 1
                counts["prior_differing_anchors"] += len(left)
            if key in changed:
                check(new[key] == expected[key], (lang, key))
                edits.append([lang, key, len(left)])
                counts["changed_anchors"] += len(left)
            if new[key] != expected[key]:
                check(key == "terms" and lang in TERMS and old[key] == new[key], (lang, key))
                path = "backend/data/visitor_terms/2026-12-08/" + lang + ".json"
                title = json.loads(read(root, AFTER, path))["title"]
                check(title.casefold().startswith(new[key].casefold()), lang)
                retained.append([lang, key, len(right)])
                counts["retained_anchors"] += len(right)
    counts["changed_labels"] = len(edits)
    counts["changed_locales"] = len({r[0] for r in edits})
    counts["retained_terms"] = len(retained)
    return {"counts": dict(counts), "edits": edits, "retained": retained}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-root", type=Path)
    print(json.dumps(compare(parser.parse_args().snapshot_root), sort_keys=True))
