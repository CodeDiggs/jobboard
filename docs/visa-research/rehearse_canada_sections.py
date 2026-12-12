"""Offline IRPR section and currency gate research. No network or runtime import."""
from datetime import date
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
from xml.etree import ElementTree as ET

MAX_BYTES = 4 * 1024 * 1024
LIMS = "{http://justice.gc.ca/lims}"
XML = "{http://www.w3.org/XML/1998/namespace}"
TARGETS = {
    "7": "Temporary resident",
    "7.01": "Nationals of certain countries",
    "7.1": "Electronic travel authorization",
    "183": "General conditions",
    "186": "No permit required",
    "187": "Business visitors",
    "188": "No permit required",
    "190": "Visa exemption — nationality",
    "199": "Application after entry",
    "200": "Work permits",
    "201": "Application for renewal",
    "202": "Temporary resident status",
    "203": "Assessment of employment offered",
    "209.11": "Foreign national — subparagraph 200(1)(c)(ii.1)",
}


def one(parent, path):
    matches = parent.findall(path)
    if len(matches) != 1:
        raise ValueError("missing or ambiguous " + path)
    return matches[0]


def text(node):
    return " ".join("".join(node.itertext()).split())


def extract(data, *, minimum_current, as_of, targets=TARGETS):
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError("byte limit or input type")
    raw = data.decode("utf-8-sig", errors="strict")
    if "\x00" in raw or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("unsafe XML declaration")
    if re.search(r"<\?xml[^?]*encoding\s*=\s*['\"](?!(?:utf-8|UTF-8)['\"])", raw):
        raise ValueError("unexpected encoding")
    root = ET.fromstring(raw)
    if root.tag != "Regulation" or root.get(XML + "lang") != "en":
        raise ValueError("wrong instrument type or language")
    identification = one(root, "Identification")
    if text(one(identification, "InstrumentNumber")) != "SOR/2002-227":
        raise ValueError("wrong instrument")
    if text(one(identification, "LongTitle")) != "Immigration and Refugee Protection Regulations":
        raise ValueError("wrong title")
    current = date.fromisoformat(root.attrib[LIMS + "current-date"])
    amended = date.fromisoformat(root.attrib[LIMS + "lastAmendedDate"])
    consolidation = one(identification, "ConsolidationDate/Date")
    consolidated = date(int(text(one(consolidation, "YYYY"))),
                        int(text(one(consolidation, "MM"))),
                        int(text(one(consolidation, "DD"))))
    if not amended <= current <= consolidated <= as_of:
        raise ValueError("inconsistent or future version dates")
    body = one(root, "Body")
    indexed = {}
    for section in body.findall("Section"):
        label = text(one(section, "Label"))
        if not label or label in indexed:
            raise ValueError("duplicate or empty body section " + label)
        indexed[label] = section
    selected = {}
    for label, heading in targets.items():
        section = indexed.get(label)
        if section is None or text(one(section, "MarginalNote")) != heading:
            raise ValueError("missing or mismatched section " + label)
        # Preserve markup and attributes as conservative evidence. A changed
        # digest requires editorial review, not automatic legal publication.
        payload = ET.tostring(section, encoding="utf-8")
        selected[label] = sha256(payload).hexdigest()
    return {
        "instrument": "SOR/2002-227",
        "current": current.isoformat(),
        "amended": amended.isoformat(),
        "consolidated": consolidated.isoformat(),
        "document_sha256": sha256(data).hexdigest(),
        "body_section_count": len(indexed),
        "sections": selected,
        "meets_external_currency_floor": current >= minimum_current,
        "minimum_current": minimum_current.isoformat(),
        "as_of": as_of.isoformat(),
    }


def fixture():
    return b'''<?xml version="1.0" encoding="utf-8"?>
<Regulation xmlns:lims="http://justice.gc.ca/lims" xml:lang="en"
  lims:current-date="2026-11-12" lims:lastAmendedDate="2026-11-03">
  <Identification><InstrumentNumber>SOR/2002-227</InstrumentNumber>
  <LongTitle>Immigration and Refugee Protection Regulations</LongTitle>
  <ConsolidationDate><Date><YYYY>2026</YYYY><MM>11</MM><DD>13</DD></Date></ConsolidationDate>
  </Identification><Body>
  <Section><MarginalNote>Temporary resident</MarginalNote><Label>7</Label>
  <Subsection><Label>(1)</Label><Text>fixture A</Text></Subsection></Section>
  <Section><MarginalNote>General conditions</MarginalNote><Label>183</Label>
  <Text>fixture B</Text></Section></Body>
  <Schedule><RegulationPiece><RelatedOrNotInForce><Section><Label>7</Label>
  <Text>historical fixture</Text></Section></RelatedOrNotInForce></RegulationPiece></Schedule>
</Regulation>'''


class Tests(unittest.TestCase):
    def read(self, data=None, floor=date(2026, 11, 12)):
        return extract(fixture() if data is None else data,
                       minimum_current=floor, as_of=date(2026, 12, 12),
                       targets={"7": TARGETS["7"], "183": TARGETS["183"]})

    def test_scope_and_duplicate_historical_label(self):
        self.assertEqual(self.read()["body_section_count"], 2)
        self.assertEqual(set(self.read()["sections"]), {"7", "183"})
        self.assertEqual(self.read()["sections"], self.read(
            fixture().replace(b"historical fixture", b"revised historical fixture"))["sections"])

    def test_subsection_change_is_localized(self):
        before = self.read()["sections"]
        after = self.read(fixture().replace(b"fixture A", b"changed"))["sections"]
        self.assertNotEqual(before["7"], after["7"])
        self.assertEqual(before["183"], after["183"])

    def test_external_currency_floor(self):
        self.assertTrue(self.read()["meets_external_currency_floor"])
        self.assertFalse(self.read(floor=date(2026, 11, 29))["meets_external_currency_floor"])

    def test_wrong_instrument_language_or_heading(self):
        for old, new in [(b"SOR/2002-227", b"SOR/2002-228"),
                         (b'xml:lang="en"', b'xml:lang="fr"'),
                         (b"Temporary resident", b"Wrong heading")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.read(fixture().replace(old, new))

    def test_duplicate_or_missing_body_sections(self):
        duplicate = b"<Section><Label>7</Label></Section></Body>"
        with self.assertRaises(ValueError):
            self.read(fixture().replace(b"</Body>", duplicate))
        with self.assertRaises(ValueError):
            self.read(fixture().replace(b"<Label>183</Label>", b"<Label>184</Label>"))

    def test_inconsistent_or_future_dates(self):
        for old, new in [(b"2026-11-03", b"2026-11-14"),
                         (b"<DD>13</DD>", b"<DD>1</DD>"),
                         (b"<YYYY>2026</YYYY>", b"<YYYY>2027</YYYY>")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.read(fixture().replace(old, new))

    def test_unsafe_and_malformed(self):
        for bad in [b"<!DOCTYPE x [<!ENTITY e 'x'>]><x>&e;</x>",
                    b"\x00<Regulation/>", b"x" * (MAX_BYTES + 1)]:
            with self.assertRaises(ValueError):
                self.read(bad)
        with self.assertRaises(ET.ParseError):
            self.read(b"<Regulation>")


if __name__ == "__main__":
    if len(sys.argv) == 4:
        path = Path(sys.argv[1])
        with path.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        print(json.dumps(extract(data, minimum_current=date.fromisoformat(sys.argv[2]),
                                 as_of=date.fromisoformat(sys.argv[3])), indent=2))
    else:
        unittest.main()
