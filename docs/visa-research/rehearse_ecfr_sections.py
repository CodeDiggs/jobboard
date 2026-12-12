"""Research-only eCFR section extraction. No network or live-state access.
Based on GPO ECFR-XML-User-Guide.md; actual Title 8 payload not yet inspected.
Run directly to execute synthetic security and fingerprint tests.
"""
import hashlib
import unittest
import unicodedata
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

MAX_BYTES = 8 * 1024 * 1024
SECTIONS = ("214.2", "274a.12")


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def extract(data, sections=SECTIONS):
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_BYTES:
        raise ValueError("invalid XML size")
    if not sections or len(set(sections)) != len(sections) or not set(sections) <= set(SECTIONS):
        raise ValueError("unreviewed or repeated requested section")
    try:
        root = ET.fromstring(data, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (ET.ParseError, DefusedXmlException) as exc:
        raise ValueError("unsafe or malformed XML") from exc
    titles = root.findall("./HEADER/FILEDESC/PUBLICATIONSTMT/IDNO[@TYPE='title']")
    bodies = root.findall("./TEXT/BODY/ECFRBRWS")
    if root.tag != "DLPSTEXTCLASS" or len(titles) != 1 or normalized(titles[0].text or "") != "8" or len(bodies) != 1:
        raise ValueError("not the documented Title 8 structure")
    results = {}
    for number in sections:
        part = number.split(".", 1)[0]
        matches = []
        for node in bodies[0].iter("DIV5"):
            if node.get("TYPE") == "PART" and normalized(node.get("N", "")) == part:
                for section in node.iter("DIV8"):
                    if section.get("TYPE") == "SECTION" and normalized(section.get("N", "")).removeprefix("§").strip() == number:
                        matches.append(section)
        if len(matches) != 1:
            raise ValueError("missing or ambiguous section: " + number)
        section = matches[0]
        headings = section.findall("HEAD")
        if len(headings) != 1 or not normalized("".join(headings[0].itertext())).startswith("§ " + number + " "):
            raise ValueError("section heading mismatch: " + number)
        # Keep every direct child, including source and amendment notes. NODE
        # is not a stable identifier; raw document hash remains separate.
        blocks = [normalized("".join(child.itertext())) for child in section]
        text = "\n".join(blocks)
        if len(text) < 80 or len(blocks) < 2:
            raise ValueError("section appears incomplete: " + number)
        results[number] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {"document_sha256": hashlib.sha256(data).hexdigest(), "sections": results}


# Intentionally fictional text; never public legal guidance.
def fixture():
    return ('''<DLPSTEXTCLASS><HEADER><FILEDESC><PUBLICATIONSTMT><IDNO TYPE="title">8</IDNO></PUBLICATIONSTMT></FILEDESC></HEADER><TEXT><BODY><ECFRBRWS><DIV1 N="1" TYPE="TITLE"><DIV5 N="214" TYPE="PART"><DIV8 N="§ 214.2" TYPE="SECTION" NODE="x"><HEAD>§ 214.2 Synthetic section.</HEAD><P>(a) This fictional example requires a hypothetical approval before a sample action.</P></DIV8></DIV5><DIV5 N="274a" TYPE="PART"><DIV8 N="§ 274a.12" TYPE="SECTION"><HEAD>§ 274a.12 Synthetic section.</HEAD><P>(b) A separate fictional example has a sample limit and a hypothetical exception.</P></DIV8></DIV5></DIV1></ECFRBRWS></BODY></TEXT></DLPSTEXTCLASS>''').encode()


class Tests(unittest.TestCase):
    def test_exact_sections(self):
        self.assertEqual(set(extract(fixture())["sections"]), set(SECTIONS))

    def test_markup_and_internal_identifier(self):
        a = extract(fixture())
        b = extract(fixture().replace(b'NODE="x"', b'NODE="y"').replace(b"hypothetical approval", b"<I>hypothetical</I> approval"))
        self.assertEqual(a["sections"], b["sections"])
        self.assertNotEqual(a["document_sha256"], b["document_sha256"])

    def test_localized_substantive_change(self):
        a = extract(fixture())["sections"]
        b = extract(fixture().replace(b"requires", b"prohibits"))["sections"]
        self.assertNotEqual(a["214.2"], b["214.2"])
        self.assertEqual(a["274a.12"], b["274a.12"])

    def test_wrong_title_part_or_heading(self):
        for data in (fixture().replace(b">8</IDNO>", b">9</IDNO>"), fixture().replace(b'N="214"', b'N="215"'), fixture().replace("§ 214.2 Synthetic".encode(), "§ 214.3 Synthetic".encode())):
            with self.subTest(data=data[:90]), self.assertRaises(ValueError):
                extract(data)

    def test_missing_duplicate_or_unreviewed_section(self):
        with self.assertRaises(ValueError):
            extract(fixture().replace('N="§ 214.2"'.encode(), 'N="§ 214.3"'.encode()))
        s = fixture(); start = s.index(b'<DIV8'); end = s.index(b'</DIV8>', start) + len(b'</DIV8>')
        with self.assertRaises(ValueError):
            extract(s[:end] + s[start:end] + s[end:])
        with self.assertRaises(ValueError):
            extract(s, ("214.20",))

    def test_unsafe_malformed_or_oversized(self):
        for data in (b'<!DOCTYPE x [<!ENTITY a "expanded">]><x>&a;</x>', b'<broken>', b'x' * (MAX_BYTES + 1), b''):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                extract(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
