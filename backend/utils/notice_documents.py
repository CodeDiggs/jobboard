"""Small, first-party documents used by country-specific government vacancy feeds."""
import io
import re

from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from utils.feed_common import fetch_response


def page(url):
    with fetch_response(url) as response:
        return BeautifulSoup(response.content, "html.parser")


def plain(element):
    return " ".join(element.get_text(" ", strip=True).split()) if element else ""


def section_after(heading, stop):
    """Keep sibling content between this heading and the next section boundary."""
    elements = []
    for item in heading.find_next_siblings():
        if stop(item):
            break
        elements.append(item)
    return elements


def pdf_text(url, max_pages=12):
    with fetch_response(url, stream=True) as response:
        content = bytearray()
        for chunk in response.iter_content(64 * 1024):
            content.extend(chunk)
            if len(content) > 8 * 1024 * 1024:
                raise ValueError("Vacancy PDF exceeds the expected size")
    if not content.startswith(b"%PDF"):
        raise ValueError("Publisher did not return a vacancy PDF")
    try:
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(p.extract_text() or "" for p in reader.pages[:max_pages])
    except PdfReadError as exc:
        raise ValueError("Unreadable vacancy PDF") from exc


def restricted(text):
    return bool(re.search(r"all rights reserved|may not be (?:reproduced|republished)|reproduction (?:is )?prohibited",
                          text, re.I))
