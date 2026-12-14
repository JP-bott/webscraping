"""Bounded, public PhilGEPS listing reader."""
import re
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from functools import lru_cache
import requests
from bs4 import BeautifulSoup

BASE = "https://philgeps.gov.ph"
FIRST = BASE + "/Indexes/viewMoreOpenTenders"
LIST = BASE + "/indexes/view-more-open-tenders"
AGENT = "PhilGEPSBidMonitor/1.0"

@lru_cache(maxsize=1)
def robots():
    try:
        r = requests.get(BASE + "/robots.txt", headers={"User-Agent": AGENT}, timeout=8, allow_redirects=False)
    except requests.RequestException as exc:
        raise ValueError(f"robots.txt check failed ({type(exc).__name__}); automated access not attempted.") from exc
    p = RobotFileParser()
    if r.status_code == 404:
        p.parse([])
    elif r.status_code != 200:
        raise ValueError(f"robots.txt check returned HTTP {r.status_code}; automated access not attempted.")
    elif "<html" in r.text.lower() or "<!doctype html" in r.text.lower():
        raise ValueError("robots.txt returned HTML instead of access rules; automated access not attempted.")
    else:
        p.parse(r.text.splitlines())
    return p

def get(url, params=None):
    prepared = requests.Request("GET", url, params=params).prepare().url
    if not robots().can_fetch(AGENT, prepared):
        raise ValueError("Automated access is disallowed by robots.txt.")
    try:
        r = requests.get(prepared, headers={"User-Agent": AGENT}, timeout=12, allow_redirects=False)
    except requests.RequestException as exc:
        raise ValueError(f"PhilGEPS listing request failed ({type(exc).__name__}).") from exc
    if r.status_code != 200:
        raise ValueError(f"PhilGEPS listing returned HTTP {r.status_code}; visit the official source to check availability.")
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
    if page == 1:
        return parse_listing(get(FIRST))
    return parse_listing(get(LIST, {"direction":"Tenders.id desc","page":page}))

def matches(row, keywords):
    terms = [x.strip() for x in keywords.split(",") if x.strip()]
    haystack = row["title"] + " " + row["agency"]
    return not terms or any(re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", haystack, re.I) for t in terms)
