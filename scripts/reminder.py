"""List what might belong on the site since the last check.

Run monthly by .github/workflows/reminder.yml, which opens an issue with the
output when there is anything to look at. Locally: `pixi run reminder`.

Looks at:
- new videos on the YouTube channels that host Tim's talks, whose title or
  description mentions napari, ndev or Monko (and are not in events.yml yet)
- decks in TimMonko/napari-talks that events.yml does not link
- releases on PyPI of the packages Tim maintains
- new public repos of TimMonko
- the CV fact-check (scripts/check_cv.py)

Standard library, plus PyYAML for the CV check. Set GH_TOKEN to avoid GitHub's unauthenticated rate limit.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TALKS = ROOT / "events.yml"

# channel id -> name; RSS needs no API key
CHANNELS = {
    "UC5qjw1vnKH7CwJWNXbwwT7w": "Tim Monko",
    "UCLhL-PB2bWuuLlLKZHUhCCQ": "BioImaging North America",
    "UCMBPBsR9WmzgefQWEyxfomg": "I2K Conference",
    "UCk-E6GY7BqkKIiXhNHi-wmA": "SciPy",
    "UCruMegFU9dg2doEGOUaAWTg": "EuroSciPy",
}
MATCH = re.compile(r"napari|ndev|monko", re.IGNORECASE)

PACKAGES = [
    "ndevio", "nbatch", "ndev-settings", "napari-ndev", "ndev-sampledata",
    "ndev-workflows", "ndev-themes", "platemapper", "napari-metadata",
]
GITHUB_USER = "TimMonko"
TALK_DECKS = "TimMonko/napari-talks"
# decks that are not talks given (samples, drafts)
IGNORE_DECKS = {"2026-08-euroscipy-sample"}

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def get(url: str) -> bytes:
    headers = {"User-Agent": "site-reminder"}
    if "api.github.com" in url and os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read()


def parse_time(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def videos(since: dt.datetime, known: str) -> list[str]:
    out = []
    for cid, name in CHANNELS.items():
        try:
            feed = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
        except (urllib.error.URLError, ET.ParseError) as e:
            out.append(f"- (could not read the {name} feed: {e})")
            continue
        for entry in feed.findall("atom:entry", NS):
            vid = entry.findtext("yt:videoId", "", NS)
            title = entry.findtext("atom:title", "", NS)
            desc = entry.findtext("media:group/media:description", "", NS)
            published = parse_time(entry.findtext("atom:published", "", NS))
            if published < since or vid in known or not MATCH.search(f"{title} {desc}"):
                continue
            out.append(f"- [{title}](https://youtu.be/{vid}), {name}, {published:%Y-%m-%d} (`youtube: {vid}`)")
    return out


def decks(known: str) -> list[str]:
    items = json.loads(get(f"https://api.github.com/repos/{TALK_DECKS}/contents/talks"))
    return [
        f"- [{d['name']}](https://timmonko.github.io/napari-talks/talks/{d['name']}/)"
        for d in items
        if d["type"] == "dir" and d["name"] not in IGNORE_DECKS and f"talks/{d['name']}" not in known
    ]


def releases(since: dt.datetime) -> list[str]:
    out = []
    for name in PACKAGES:
        try:
            info = json.loads(get(f"https://pypi.org/pypi/{name}/json"))
        except urllib.error.URLError:
            continue
        for version, files in info["releases"].items():
            if files and min(parse_time(f["upload_time_iso_8601"]) for f in files) >= since:
                out.append(f"- [{name} {version}](https://pypi.org/project/{name}/{version}/)")
    return out


def repos(since: dt.datetime) -> list[str]:
    items = json.loads(get(f"https://api.github.com/users/{GITHUB_USER}/repos?type=owner&sort=created&per_page=50"))
    return [
        f"- [{r['name']}]({r['html_url']}): {r['description'] or 'no description'}"
        for r in items
        if not r["fork"] and parse_time(r["created_at"]) >= since
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=35, help="look back this many days (default 35)")
    parser.add_argument("--issue", action="store_true", help="open a GitHub issue with gh (CI)")
    args = parser.parse_args()

    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    known = TALKS.read_text(encoding="utf-8")
    sections = {
        "Videos that may be talks (add to `events.yml`)": videos(since, known),
        "napari-talks decks not in `events.yml`": decks(known),
        "Package releases (Projects page)": releases(since),
        "New repos (Projects page)": repos(since),
    }
    # the CV fact-check (needs PyYAML): publications vs Crossref, missing
    # papers, broken links
    check = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_cv.py")], capture_output=True, text=True)
    if check.returncode != 0:
        sections["CV check (`pixi run cv-check`)"] = [check.stdout.strip() or check.stderr.strip()[-2000:]]
    found = {k: v for k, v in sections.items() if v}
    if not found:
        print(f"Nothing new since {since:%Y-%m-%d}.")
        return 0

    body = f"Things that may belong on the site, since {since:%Y-%m-%d}. Add what is worth it, then close this issue.\n"
    for heading, lines in found.items():
        body += f"\n## {heading}\n\n" + "\n".join(lines) + "\n"
    print(body)
    if args.issue:
        title = f"Site check: {dt.date.today():%Y-%m}"
        subprocess.run(["gh", "issue", "create", "--title", title, "--body", body], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
