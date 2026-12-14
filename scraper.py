"""Bounded, public PhilGEPS listing reader."""
import re
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from functools import lru_cache
import time
import requests
from bs4 import BeautifulSoup

BASE = "https://philgeps.gov.ph"
LIST = BASE + "/indexes/view-more-open-tenders"
AGENT = "PhilGEPSBidMonitor/1.0"

@lru_cache(maxsize=1)
def robots():
    r = requests.get(BASE + "/robots.txt", headers={"User-Agent": AGENT}, timeout=8)
    p = RobotFileParser()
    if r.status_code == 404:
        p.parse([])
    else:
        r.raise_for_status()
        p.parse(r.text.splitlines())
    return p

def get(url, params=None):
    prepared = requests.Request("GET", url, params=params).prepare().url
    if not robots().can_fetch(AGENT, prepared):
        raise ValueError("Automated access is disallowed by robots.txt.")
    r = requests.get(prepared, headers={"User-Agent": AGENT}, timeout=12, allow_redirects=False)
    if r.status_code != 200:
        raise ValueError(f"PhilGEPS returned HTTP {r.status_code}; retry later or visit the source.")
    return r.text

def parse_listing(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for tr in soup.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 7:
            continue
        a = cells[0].find("a", href=True)
        if not a:
            continue
        url = urljoin(BASE, a["href"])
        parsed = urlparse(url)
        if parsed.netloc != "philgeps.gov.ph" or parsed.scheme != "https" or not re.search(r"/view-?live-?tender-?details/", parsed.path, re.I):
            continue
        vals = [c.get_text(" ", strip=True) for c in cells]
        ref = vals[0]
        rows[ref] = dict(zip(("reference","title","mode","classification","agency","published","closing"), vals[:7]), url=url)
    if not rows and "Bid Notice Reference Number" not in soup.get_text(" ", strip=True):
        raise ValueError("Unexpected PhilGEPS page format; no listing recognized.")
    if not rows and not re.search(r"\b(?:no records|0 record|no results)\b", soup.get_text(" ",strip=True), re.I):
        raise ValueError("No recognizable tender rows; source layout may have changed.")
    return list(rows.values())

def fetch_page(page):
    # Browser batches requests one page at a time.
    return parse_listing(get(LIST, {"direction":"Tenders.id desc","page":page}))

def matches(row, keywords):
    terms = [x.strip() for x in keywords.split(",") if x.strip()]
    haystack = row["title"] + " " + row["agency"]
    return not terms or any(re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", haystack, re.I) for t in terms)
