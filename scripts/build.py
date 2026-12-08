"""Write the generated pages: _generated/cv.md and _generated/projects.md.

Sources: cv/cv.yml, cv/publications.yml and events.yml (the CV), and
projects.yml (the Projects page). cv.qmd and projects.qmd include them; Quarto renders the CV as a page and a
PDF (Typst). Runs before every render (the pixi render and preview tasks).
Edit the YAML, never the generated files.

The CV's Markdown carries raw Typst (`...`{=typst}) for the PDF layout in
cv/typst-show.typ; the HTML page drops it.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CV = ROOT / "cv"
OUT = ROOT / "_generated"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# --- dates ------------------------------------------------------------------


def fmt_one(d) -> str:
    """2026 | 2026-07 | 2026-07-13 | date object -> 'Jul 2026' or '2026'."""
    if isinstance(d, (dt.date, dt.datetime)):
        return f"{MONTHS[d.month - 1]} {d.year}"
    s = str(d).strip()
    if s == "present":
        return "present"
    parts = s.split("-")
    if len(parts) >= 2 and parts[1].isdigit():
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return s


def when(item: dict) -> str:
    """The date column: a date, a list of dates, or a start–end range."""
    if item.get("when"):
        return str(item["when"])
    if "start" in item:
        start, end = item["start"], item.get("end")
        if end is None:
            return fmt_one(start)
        a, b = fmt_one(start), fmt_one(end)
        # Jul 2026–Jul 2026 reads badly; same month and year -> one date
        return a if a == b else f"{a}–{b}"
    d = item.get("date")
    if d is None:
        return ""
    if isinstance(d, str) and "," in d:
        return ", ".join(fmt_one(x) for x in d.split(","))
    return fmt_one(d)


def event_date(t: dict) -> str:
    """events.yml: date (and end); `start` there is seconds into the video."""
    if t.get("when"):
        return str(t["when"])
    return when({"start": t["date"], "end": t["end"]}) if t.get("end") else fmt_one(t["date"])


def sort_key(item: dict) -> str:
    d = item.get("start", item.get("date", ""))
    return str(d).split(",")[-1].strip()


# --- Typst -------------------------------------------------------------------


def typst(code: str) -> str:
    """Raw inline Typst for the PDF; the HTML page drops it."""
    return f"`{code}`{{=typst}}"


def typst_block(code: str) -> str:
    return f"```{{=typst}}\n{code}\n```"


# --- CV pieces ---------------------------------------------------------------


def entry(title: str, date: str, lines: list[str] | None = None, bullets: list[str] | None = None) -> str:
    """One CV entry: title on the left, date on the right, details below.

    The PDF wraps it in #cv-entry, which keeps an entry on one page, and its
    first line in #cv-row[title][date] (two columns, so a long title wraps
    beside its date); the HTML page styles the .cv-* classes (styles.css).
    """
    out = [
        "::: {.cv-item}",
        typst_block("#cv-entry["),
        f"{typst('#cv-row[')}[{title}]{{.cv-title}}{typst('][')} [{date}]{{.cv-date}}{typst(']')}",
    ]
    details = [line for line in lines or [] if line]
    if details:
        # one paragraph with hard line breaks: tighter than a paragraph per line
        out.append("\n" + typst("#cv-detail[") + "[" + "\\\n".join(details) + "]{.cv-where}" + typst("]"))
    if bullets:
        out.append("")
        out += [f"- {b}" for b in bullets]
    out.append("\n" + typst_block("]"))
    out.append(":::\n")
    return "\n".join(out)


def section(heading: str, body: list[str]) -> str:
    return f"## {heading}\n\n" + "\n".join(body) if body else ""


def talk_links(t: dict) -> str:
    links = []
    if t.get("youtube"):
        start = f"?t={t['start']}" if t.get("start") else ""
        links.append(f"[video](https://youtu.be/{t['youtube']}{start})")
    for key in ("slides", "materials", "abstract"):
        if t.get(key):
            links.append(f"[{key}]({t[key]})")
    return " · ".join(links)


def publication(p: dict) -> str:
    authors = list(p["authors"])
    if p.get("me"):
        mine = authors[p["me"] - 1]
        # bold Tim's name only (a group entry: "napari contributors, including TR Monko")
        authors[p["me"] - 1] = mine.replace("TR Monko", "**TR Monko**") if "including" in mine else f"**{mine}**"
    parts = [", ".join(authors) + "."]
    parts.append(f"{p['title']}.")
    if p.get("status") == "in-preparation":
        parts.append("*In preparation.*")
    elif p.get("type") == "software":
        parts.append(f"Software, *{p['journal']}* ({p['year']}).")
    else:
        parts.append(f"*{p['journal']}* ({p['year']}).")
    if p.get("doi"):
        parts.append(f"[doi:{p['doi']}](https://doi.org/{p['doi']})")
    if p.get("note"):
        parts.append(f"({p['note']})")
    return "1. " + " ".join(parts)


# --- the Projects page --------------------------------------------------------


def repo_url(repo: str) -> str:
    return f"https://github.com/{repo}"


def repo_chips(repos: list[str]) -> str:
    return "[" + " ".join(f"[{r.split('/')[-1]}]({repo_url(r)})" for r in repos) + "]{.repos}"


def link_row(links: list[dict]) -> str:
    return "[" + " ".join(f"[{l['text']}]({l['href']})" for l in links) + "]{.links}"


def project_card_md(card: dict) -> str:
    out = ["::: {.card .project-card}", f"### {card['title']}", "", card["text"].strip(), ""]
    if card.get("links"):
        out += [link_row(card["links"]), ""]
    if card.get("repos"):
        out += [repo_chips(card["repos"]), ""]
    out.append(":::")
    return "\n".join(out)


def projects_page(groups: list[dict]) -> str:
    out = ["<!-- Generated by scripts/build.py from projects.yml. Do not edit. -->\n"]
    for g in groups:
        out += ["::: {.project-group}", f"## {g['name']}", ""]
        intro = g.get("intro", "").strip()
        if g.get("links"):
            intro += " " + " · ".join(f"[{l['text']}]({l['href']})" for l in g["links"])
        if intro:
            out += [intro.strip(), ""]
        out.append("::: {.project-grid}")
        out += [project_card_md(c) for c in g["cards"]]
        out += [":::", ":::", ""]
    return "\n".join(out)


# --- the CV ------------------------------------------------------------------


def of_kind(events: list[dict], category: str) -> list[dict]:
    return sorted((e for e in events if e["categories"][0] == category), key=lambda e: str(e["date"]), reverse=True)


def cv_page(cv: dict, pubs: list[dict], events: list[dict]) -> str:
    out = ["<!-- Generated by scripts/build.py from cv/*.yml and events.yml. Do not edit. -->\n"]
    out.append("[" + " · ".join(f"[{l['text']}]({l['href']})" for l in cv["links"]) + "]{.cv-links}\n")

    out.append(section("Education", [
        entry(f"**{e['degree']}**", when(e), [e["where"], e.get("detail")]) for e in cv["education"]
    ]))
    out.append(section("Experience", [
        entry(f"**{r['title']}**", when(r), [r["where"], f"Lab of {r['with']}" if r.get("with") else None], r.get("bullets"))
        for r in cv["experience"]
    ]))

    out.append(section("Publications", [publication(p) for p in pubs] + [""]))

    # talks: from the Events page (talks and demos; the poster is under Posters),
    # then research talks from cv.yml
    given = of_kind(events, "talk") + [e for e in of_kind(events, "other") if e.get("kind") == "demo"]
    rows = [entry(f"**{t['title']}**", event_date(t), [t.get("event"), talk_links(t)])
            for t in sorted(given, key=lambda t: str(t["date"]), reverse=True)]
    rows += [entry(f"**{t['title']}**", when(t), [t["where"]]) for t in sorted(cv["talks"], key=sort_key, reverse=True)]
    out.append(section("Talks", rows))
    out.append(section("Workshops and tutorials", [
        entry(f"**{t['title']}**", event_date(t),
              [(t.get("event") or "") + (f", with {t['with']}" if t.get("with") else ""), talk_links(t)])
        for t in of_kind(events, "workshop")
    ]))
    out.append(section("Hackathons and sprints", [
        entry(f"**{e['title']}**", event_date(e), [e.get("event"), e.get("detail"), talk_links(e)])
        for e in of_kind(events, "hackathon")
    ]))

    out.append(section("Teaching", [
        entry(f"**{t['title']}**", when(t), [t["where"]], t.get("bullets")) for t in cv["teaching"]
    ]))
    out.append(section("Mentorship", [
        f"- **{m['name']}**, {m['who']}. {m['project']}" for m in cv["mentorship"]
    ] + [""]))

    posters = []
    for p in cv["posters"]:
        authors = p["authors"].replace("TR Monko", "**TR Monko**")
        posters.append(f"1. {authors}. {p['title']}. *{p['where']}*, {when(p)}.")
    out.append(section("Posters", posters + [""]))

    out.append(section("Peer review", [entry(f"**{r['title']}**", when(r), [r.get("detail")]) for r in cv["peer_review"]]))
    out.append(section("Service", [
        entry(f"**{s['title']}**", when(s), [s.get("detail")]) for s in sorted(cv["service"], key=sort_key, reverse=True)
    ]))
    out.append(section("Awards and honors", [
        entry(f"**{a['title']}**", when(a), [a.get("detail")]) for a in sorted(cv["awards"], key=sort_key, reverse=True)
    ]))
    out.append(section("Training", [entry(f"**{t['title']}**", when(t), [t["where"]]) for t in cv["training"]]))
    return "\n".join(x for x in out if x) + "\n"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "projects.md").write_text(projects_page(load(ROOT / "projects.yml")), encoding="utf-8")
    cv = cv_page(load(CV / "cv.yml"), load(CV / "publications.yml"), load(ROOT / "events.yml"))
    (OUT / "cv.md").write_text(cv, encoding="utf-8")


if __name__ == "__main__":
    main()
