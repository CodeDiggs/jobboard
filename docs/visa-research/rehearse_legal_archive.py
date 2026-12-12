"""Offline archive safety rehearsal, not a Lovdata adapter or live fetch.

Limits are research defaults, not verified against actual publisher payloads.
Requires an explicitly identified member path from a separately reviewed manifest.
Never writes extracted files, follows links, or infers a legal change.
"""
import bz2
import hashlib
import io
import tarfile
import unittest
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException


MAX_COMPRESSED = 32 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_MEMBER = 8 * 1024 * 1024
MAX_ENTRIES = 30000


def safe_name(name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("unsafe archive member name")
    if any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError("unsafe archive member path")
    if any(ord(c) < 32 for c in name):
        raise ValueError("unsafe archive member characters")
    return name


def selected_xml(data, target, *, compressed_limit=MAX_COMPRESSED,
                 expanded_limit=MAX_EXPANDED, member_limit=MAX_MEMBER,
                 entry_limit=MAX_ENTRIES):
    safe_name(target)
    if not target.endswith(".xml"):
        raise ValueError("expected reviewed XML member")
    if not isinstance(data, bytes) or not 0 < len(data) <= compressed_limit:
        raise ValueError("compressed archive size out of bounds")
    decoder = bz2.BZ2Decompressor()
    try:
        expanded = decoder.decompress(data, max_length=expanded_limit + 1)
    except (OSError, EOFError) as exc:
        raise ValueError("invalid bzip2 archive") from exc
    if len(expanded) > expanded_limit or not decoder.eof or decoder.unused_data:
        raise ValueError("oversized, incomplete, or concatenated bzip2 stream")
    seen = set()
    selected = None
    try:
        with tarfile.open(fileobj=io.BytesIO(expanded), mode="r:") as archive:
            for count, member in enumerate(archive, 1):
                if count > entry_limit:
                    raise ValueError("too many archive members")
                name = safe_name(member.name.rstrip("/") if member.isdir() else member.name)
                if name in seen:
                    raise ValueError("duplicate archive member")
                seen.add(name)
                if member.isdir():
                    continue
                if not member.isfile() or member.sparse is not None:
                    raise ValueError("nonregular or sparse archive member")
                if not 0 <= member.size <= member_limit:
                    raise ValueError("member size out of bounds")
                if name == target:
                    handle = archive.extractfile(member)
                    if handle is None:
                        raise ValueError("missing member stream")
                    with handle:
                        selected = handle.read(member_limit + 1)
                    if len(selected) != member.size or not selected:
                        raise ValueError("incomplete XML member")
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise ValueError("malformed tar archive") from exc
    if selected is None:
        raise ValueError("reviewed member not found")
    try:
        ET.fromstring(selected, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (ET.ParseError, DefusedXmlException) as exc:
        raise ValueError("unsafe or malformed XML") from exc
    return {"archive_sha256": hashlib.sha256(data).hexdigest(),
            "member_sha256": hashlib.sha256(selected).hexdigest(),
            "member": target}


TARGET = "fictional/immigration.xml"
XML = b"<fixture><text>Hypothetical example only.</text></fixture>"


def archive(entries):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as f:
        for name, payload, kind in entries:
            info = tarfile.TarInfo(name)
            info.type = kind
            if kind == tarfile.REGTYPE:
                info.size = len(payload)
                f.addfile(info, io.BytesIO(payload))
            else:
                info.linkname = TARGET
                f.addfile(info)
    return bz2.compress(out.getvalue())


class Tests(unittest.TestCase):
    def valid(self):
        return archive([(TARGET, XML, tarfile.REGTYPE)])

    def test_exact_member_and_digest(self):
        result = selected_xml(self.valid(), TARGET)
        self.assertEqual(result["member_sha256"], hashlib.sha256(XML).hexdigest())

    def test_missing_member(self):
        with self.assertRaises(ValueError):
            selected_xml(self.valid(), "fictional/missing.xml")

    def test_traversal_and_absolute_paths(self):
        for name in ("../other.xml", "/other.xml", "fictional/../other.xml", "C:/other.xml"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                selected_xml(archive([(TARGET, XML, tarfile.REGTYPE), (name, XML, tarfile.REGTYPE)]), TARGET)

    def test_duplicate_and_link(self):
        for kind in (tarfile.REGTYPE, tarfile.SYMTYPE, tarfile.LNKTYPE):
            name = TARGET if kind == tarfile.REGTYPE else "fictional/link.xml"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                selected_xml(archive([(TARGET, XML, tarfile.REGTYPE), (name, XML, kind)]), TARGET)

    def test_limits(self):
        for bounds in ({"compressed_limit": 8}, {"expanded_limit": 512}, {"member_limit": 8}, {"entry_limit": 0}):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                selected_xml(self.valid(), TARGET, **bounds)

    def test_bad_and_concatenated_compression(self):
        for data in (b"invalid", self.valid()[:-8], self.valid() + self.valid()):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                selected_xml(data, TARGET)

    def test_malicious_xml(self):
        for payload in (b'<broken>', b'<!DOCTYPE a [<!ENTITY x "expanded">]><a>&x;</a>'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                selected_xml(archive([(TARGET, payload, tarfile.REGTYPE)]), TARGET)


if __name__ == "__main__":
    unittest.main(verbosity=2)
