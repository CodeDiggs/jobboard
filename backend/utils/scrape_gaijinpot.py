import re
from decimal import Decimal
from itertools import islice
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from utils.locations import region_terms

BASE = "https://jobs.gaijinpot.com"
START = BASE + "/en/job"


def _board_url(base, href):
    url = urlsplit(urljoin(base, href))
    if url.scheme != "https" or url.netloc != urlsplit(BASE).netloc:
        raise ValueError("Unexpected GaijinPot link destination")
    return url._replace(fragment="").geturl()


def _single_salary(text):
    # Keep the source wording for ranges, units and negotiable amounts.
    match = re.fullmatch(r"(?:¥|JPY\s*)([\d,]+(?:\.\d+)?)([KM]?)(?:\s*/\s*(?:Hour|Day|Week|Month|Year))?", text, re.I)
    if not match:
        return None
    factor = {"": 1, "K": 1000, "M": 1000000}[match[2].upper()]
    return int(Decimal(match[1].replace(",", "")) * factor)


def parse_page(html, page_url=START):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("div.card.gpjs-open-link")
    if not cards and not soup.find(string=re.compile(r"^\s*No jobs found[.!]?\s*$", re.I)):
        raise ValueError("Unrecognized GaijinPot results page")
    jobs = []
    for card in cards:
        link = card.select_one("h3.card-heading a[href]")
        if not link or not link.get_text(strip=True):
            raise ValueError("A GaijinPot listing is missing its title or link")
        url = _board_url(page_url, link["href"])
        match = re.search(r"/job/(\d+)(?:/|$)", urlsplit(url).path)
        if not match:
            raise ValueError("A GaijinPot listing has an unrecognized job URL")
        details = {}
        for label in card.select("dl dt"):
            value = label.find_next_sibling()
            if value and value.name == "dd":
                details[label.get_text(strip=True)] = value.get_text(" ", strip=True)
        salary = details.get("Salary", "")
        jobs.append({
            "id": match[1], "source": "gaijinpot", "title": link.get_text(" ", strip=True),
            "apply_url": url, "country": "Japan", "region": details.get("Location", ""),
            "company": details.get("Company"), "salary_text": salary or None,
            "salary": _single_salary(salary), "currency": "JPY" if "¥" in salary or "JPY" in salary else None,
            "visa_type": details.get("Visa"), "description": None,
        })
    next_link = soup.select_one("ul.pagination a.pagination_next[href]")
    if not next_link:
        for item in soup.select("ul.pagination li"):
            page_range = re.fullmatch(r"[\d,]+\s*[-–]\s*([\d,]+)\s+of\s+([\d,]+)", item.get_text(strip=True), re.I)
            if page_range and int(page_range[1].replace(",", "")) < int(page_range[2].replace(",", "")):
                raise ValueError("Incomplete GaijinPot pagination")
    return jobs, _board_url(page_url, next_link["href"]) if next_link else None


def fetch_gaijinpot_jobs(limit=None, region=None):
    url = START
    seen_pages = set()
    jobs = {}
    terms = [term.casefold() for term in region_terms(region)] if region else []
    with requests.Session() as session:
        session.headers["User-Agent"] = "CodeDiggsJobBoard/1.0 (+https://codediggs.com/)"
        while url and (limit is None or len(jobs) < limit):
            if url in seen_pages:
                raise ValueError("GaijinPot pagination repeated a page")
            seen_pages.add(url)
            response = session.get(url, timeout=15)
            response.raise_for_status()
            rows, url = parse_page(response.text, url)
            for row in rows:
                if not terms or any(term in row["region"].casefold() for term in terms):
                    jobs.setdefault(row["id"], row)
    return list(islice(jobs.values(), limit))
