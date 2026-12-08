"""Fact-check the CV and the talks against public records.

    pixi run cv-check

- each DOI in cv/publications.yml: title, year and author count vs Crossref
- papers by Tim on Europe PMC or ORCID that are not in publications.yml
  (preprints are skipped when their published version is listed)
- every link in events.yml, writing.yml, projects.yml and cv/*.yml still answers

Prints a report; exits 1 when something needs a look, so CI can flag it.
"""

from __future__ import annotations

import difflib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ORCID = "0000-0003-4905-757X"
EUROPEPMC_QUERY = 'AUTH:"Monko T" OR AUTH:"Monko TR"'


def get_json(url: str, headers: dict | None = None):
    req = urllib.request.Request(url, headers={"User-Agent": "cv-check", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def same_title(title: str, titles: set[str]) -> bool:
    """Titles match when nearly equal: preprints and records drop a 'the'."""
    t = norm(title)
    return any(difflib.SequenceMatcher(None, t, x).ratio() > 0.9 for x in titles)


def check_dois(pubs: list[dict]) -> list[str]:
    problems = []
    for p in pubs:
        doi = p.get("doi")
        if not doi or p.get("type") == "software":  # DataCite, not Crossref
            continue
        try:
            m = get_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}")["message"]
        except OSError as e:  # URLError, timeouts
            problems.append(f"{doi}: Crossref lookup failed ({e})")
            continue
        title = (m.get("title") or [""])[0]
        year = (m.get("published") or {}).get("date-parts", [[None]])[0][0]
        n_authors = len(m.get("author", []))
        if norm(title) != norm(p["title"]):
            problems.append(f"{doi}: title differs\n    CV:       {p['title']}\n    Crossref: {title}")
        if year and p.get("year") and int(year) != int(p["year"]):
            problems.append(f"{doi}: year {p['year']} on the CV, {year} on Crossref")
        if n_authors and n_authors != len(p["authors"]):
            names = ", ".join(f"{a.get('given', '')[:1]} {a.get('family', '')}" for a in m["author"])
            problems.append(f"{doi}: {len(p['authors'])} authors on the CV, {n_authors} on Crossref: {names}")
    return problems


def missing_papers(pubs: list[dict]) -> list[str]:
    listed_dois = {p["doi"].lower() for p in pubs if p.get("doi")}
    listed_titles = {norm(p["title"]) for p in pubs}
    found = []
    q = urllib.parse.quote(EUROPEPMC_QUERY)
    try:
        res = get_json(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&format=json&pageSize=100")
        for r in res["resultList"]["result"]:
            doi = (r.get("doi") or "").lower()
            if doi in listed_dois or same_title(r["title"], listed_titles):
                continue
            kind = "preprint" if r.get("source") == "PPR" else "paper"
            found.append(f"Europe PMC {kind}: {r['title']} ({r.get('pubYear')}) doi:{doi or '?'}")
    except OSError as e:  # URLError, timeouts
        found.append(f"Europe PMC lookup failed ({e})")
    try:
        res = get_json(f"https://pub.orcid.org/v3.0/{ORCID}/works", {"Accept": "application/json"})
        for g in res.get("group", []):
            s = g["work-summary"][0]
            title = s["title"]["title"]["value"]
            ids = [i["external-id-value"].lower() for i in (s.get("external-ids") or {}).get("external-id", []) if i["external-id-type"] == "doi"]
            if any(i in listed_dois for i in ids) or same_title(title, listed_titles) or s.get("type") == "preprint":
                continue
            found.append(f"ORCID {s.get('type')}: {title}")
    except OSError as e:  # URLError, timeouts
        found.append(f"ORCID lookup failed ({e})")
    return found


def links() -> list[str]:
    text = "".join(p.read_text(encoding="utf-8") for p in [ROOT / "events.yml", ROOT / "writing.yml", ROOT / "projects.yml", *sorted((ROOT / "cv").glob("*.yml"))])
    urls = sorted(set(re.findall(r"https?://[^\s\")\]]+", text)))
    urls += [f"https://doi.org/{d}" for d in re.findall(r"^\s+doi: (\S+)", text, re.M)]
    broken = []
    for url in urls:
        try:
            req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0 cv-check"})
            with urllib.request.urlopen(req, timeout=30):
                pass
        except urllib.error.HTTPError as e:
            # some publishers refuse bots (403); only report clear failures
            if e.code in (404, 410):
                broken.append(f"{e.code} {url}")
        except OSError as e:  # URLError, timeouts
            broken.append(f"unreachable {url} ({getattr(e, 'reason', e)})")
    return broken


def main() -> int:
    pubs = yaml.safe_load((ROOT / "cv" / "publications.yml").read_text(encoding="utf-8"))
    report = {
        "Publications that differ from Crossref": check_dois(pubs),
        "Papers that may be missing from publications.yml": missing_papers(pubs),
        "Broken links": links(),
    }
    bad = False
    for heading, items in report.items():
        print(f"## {heading}: {len(items) or 'none'}")
        for i in items:
            print(f"- {i}")
        bad |= bool(items)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
