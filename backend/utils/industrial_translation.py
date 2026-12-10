"""Reviewed Swedish CNC work and candidate-clause grammar.

Full sentences, not vacancy IDs: do not infer an employer, duty, possession
or requirement from nearby text. Unknown or qualified variants remain with
the ordinary translator.
"""
import json
import re
from pathlib import Path

TERMS = json.loads((Path(__file__).resolve().parents[1] / "data" /
                    "reviewed_industrial_prose.json").read_text(encoding="utf-8"))

PATTERNS = (
    ("opening", re.compile(
        r"(?:som|i rollen som) CNC-operatör arbetar du i produktionen med (?P<ours>våra )?CNC-styrda maskiner\.",
        re.I)),
    ("duties", re.compile(
        r"du ansvarar för att (?:rigga|ställa in), justera och köra maskinerna (?:samt|och) "
        r"säkerställa att produktionen flyter på med rätt kvalitet och effektivitet\.", re.I)),
    ("seeking", re.compile(
        r"vi söker (?:dig|en person) (?:som har|med) erfarenhet av CNC-bearbetning\.", re.I)),
    ("qualities", re.compile(
        r"du är praktiskt lagd, noggrann och trivs i en roll där du får arbeta nära maskiner, detaljer och produktion\.",
        re.I)),
)
# Locate only recognized full clauses at sentence boundaries, preserving all
# untouched whitespace, punctuation and any intervening unfamiliar text.
CLAUSES = re.compile(
    r"(?:^|(?<=[.!?\r\n]))[^\S\r\n]*(?:" +
    "|".join(pattern.pattern for _, pattern in PATTERNS) +
    r")(?=\s|$)", re.I)


def industrial_parts(text):
    pieces, pos = [], 0
    for match in CLAUSES.finditer(text):
        if match.start() > pos:
            pieces.append(text[pos:match.start()])
        pieces.append(match[0])
        pos = match.end()
    if pos < len(text):
        pieces.append(text[pos:])
    return pieces


def industrial_statement(text, target):
    terms = TERMS.get(target)
    if not terms:
        return None
    for kind, pattern in PATTERNS:
        if match := pattern.fullmatch(text):
            if kind == "opening":
                machines = terms["our_machines"] if match["ours"] else terms["machines"]
                return terms[kind].format(machines=machines)
            return terms[kind]
    return None
