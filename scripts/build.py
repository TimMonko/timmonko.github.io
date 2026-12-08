"""Write the generated pages: _generated/cv.md and _generated/projects.md.

Sources: cv/cv.yml, cv/publications.yml, talks.yml and projects.yml. cv.qmd
and projects.qmd include the results; Quarto renders the CV as a page and a
PDF (Typst). Runs before every render (the pixi render and preview tasks).
Edit the YAML, never the generated files.

The CV's Markdown carries raw Typst (`...`{=typst}) for the PDF layout in
cv/typst-show.typ; the HTML page drops it.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CV = ROOT / "cv"
OUT = ROOT / "_generated"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
# the CV lists the project groups in this order (the Projects page: as in the file)
CV_GROUPS = ["napari", "ndev-kit", "sites"]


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


def talk_date(t: dict) -> str:
    """talks.yml: `start` there is seconds into the video, not a date."""
    return str(t["when"]) if t.get("when") else fmt_one(t["date"])


def sort_key(item: dict) -> str:
    d = item.get("start", item.get("date", ""))
    return str(d).split(",")[-1].strip()


# --- Typst -------------------------------------------------------------------


def typst(code: str) -> str:
    """Raw inline Typst for the PDF; the HTML page drops it."""
    return f"`{code}`{{=typst}}"


def typst_block(code: str) -> str:
    return f"```{{=typst}}\n{code}\n```"


def typst_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def md_to_typst(text: str) -> str:
    """The little Markdown the cards use (links, plain text) as Typst markup."""
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
        out.append(escape_typst(text[pos:m.start()]))
        out.append(f"#link({typst_str(m.group(2))})[{escape_typst(m.group(1))}]")
        pos = m.end()
    out.append(escape_typst(text[pos:]))
    return "".join(out)


def escape_typst(s: str) -> str:
    return re.sub(r"([\\#$*_@<>\[\]~`])", r"\\\1", s)


# --- CV pieces ---------------------------------------------------------------


def entry(title: str, date: str, lines: list[str] | None = None, bullets: list[str] | None = None,
          extra: str = "") -> str:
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
    if extra:
        out.append("\n" + extra)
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
        authors[p["me"] - 1] = f"**{authors[p['me'] - 1]}**"
    parts = [", ".join(authors) + "."]
    parts.append(f"{p['title']}.")
    if p.get("status") == "in-preparation":
        parts.append("*In preparation.*")
    else:
        parts.append(f"*{p['journal']}* ({p['year']}).")
    if p.get("doi"):
        parts.append(f"[doi:{p['doi']}](https://doi.org/{p['doi']})")
    if p.get("note"):
        parts.append(f"({p['note']})")
    return "1. " + " ".join(parts)


# --- projects (the Projects page and the CV) ----------------------------------


def repo_url(repo: str) -> str:
    return f"https://github.com/{repo}"


def repo_chips(repos: list[str]) -> str:
    return "[" + " ".join(f"[{r.split('/')[-1]}]({repo_url(r)})" for r in repos) + "]{.repos}"


def link_row(links: list[dict]) -> str:
    return "[" + " ".join(f"[{l['text']}]({l['href']})" for l in links) + "]{.links}"


def project_card_md(card: dict, heading: str) -> str:
    """One card for the HTML: a Bootstrap card, as on the Projects page."""
    out = ["::: {.card .project-card}", heading, "", card["text"].strip(), ""]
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
        out += [project_card_md(c, f"### {c['title']}") for c in g["cards"]]
        out += [":::", ":::", ""]
    return "\n".join(out)


def cv_cards(cards: list[dict]) -> str:
    """The group's cards: a card grid on the page, a boxed grid in the PDF."""
    html = ["::: {.content-visible when-format=\"html\"}", "::: {.project-grid .cv-cards}"]
    html += [project_card_md({**c, "links": None}, f"[{c['title']}]{{.card-title}}") for c in cards]
    html += [":::", ":::"]
    calls = []
    for c in cards:
        repos = ", ".join(f"({typst_str(r.split('/')[-1])}, {typst_str(repo_url(r))})" for r in c.get("repos", []))
        calls.append(f"  cv-card([{escape_typst(c['title'])}], [{md_to_typst(c['text'].strip())}], ({repos},)),")
    pdf = typst_block("#cv-cards(\n" + "\n".join(calls) + "\n)")
    return "\n".join(html) + "\n\n" + pdf


def cv_projects(groups: list[dict]) -> list[str]:
    by_id = {g["id"]: g for g in groups}
    rows = []
    for gid in CV_GROUPS:
        g = by_id[gid]
        if g.get("cv") is False:
            continue
        intro = g.get("cv_intro", g.get("intro", "")).strip()
        if g.get("links"):
            intro += " " + " · ".join(f"[{l['text']}]({l['href']})" for l in g["links"])
        rows.append(entry(f"**{g['name']}** — {g['role']}", when(g), [intro], extra=cv_cards(g["cards"])))
    return rows


# --- the CV ------------------------------------------------------------------


def cv_page(cv: dict, pubs: list[dict], talks: list[dict], groups: list[dict]) -> str:
    out = ["<!-- Generated by scripts/build.py from cv/*.yml, talks.yml and projects.yml. Do not edit. -->\n"]
    out.append("[" + " · ".join(f"[{l['text']}]({l['href']})" for l in cv["links"]) + "]{.cv-links}\n")

    out.append(section("Open-source work", cv_projects(groups)))

    # talks: the Talks page (talks and demos, not the poster) and research talks from cv.yml
    given = [t for t in talks if t["categories"][0] in ("talk", "demo") and not t.get("poster")]
    rows = [
        entry(f"**{t['title']}**", talk_date(t), [t["event"], talk_links(t)])
        for t in sorted(given, key=lambda t: str(t["date"]), reverse=True)
    ]
    rows += [entry(f"**{t['title']}**", when(t), [t["where"]]) for t in sorted(cv["talks"], key=sort_key, reverse=True)]
    out.append(section("Talks", rows))

    workshops = [t for t in talks if t["categories"][0] == "workshop"]
    rows = [
        entry(f"**{t['title']}**", talk_date(t),
              [t["event"] + (f", with {t['with']}" if t.get("with") else ""), talk_links(t)])
        for t in sorted(workshops, key=lambda t: str(t["date"]), reverse=True)
    ]
    out.append(section("Workshops and tutorials", rows))
    out.append(section("Hackathons and sprints", [
        entry(f"**{e['title']}**", when(e), [e["where"], e.get("detail")]) for e in sorted(cv["events"], key=sort_key, reverse=True)
    ]))

    out.append(section("Publications", [publication(p) for p in pubs] + [""]))

    out.append(section("Research experience", [
        entry(f"**{r['title']}**", when(r), [r["where"], f"Lab of {r['with']}" if r.get("with") else None], r.get("bullets"))
        for r in cv["research"]
    ]))
    out.append(section("Education", [
        entry(f"**{e['degree']}**", when(e), [e["where"], e.get("detail")]) for e in cv["education"]
    ]))
    out.append(section("Teaching", [
        entry(f"**{t['title']}**", when(t), [t["where"]], t.get("bullets")) for t in cv["teaching"]
    ]))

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
    groups = load(ROOT / "projects.yml")
    OUT.mkdir(exist_ok=True)
    (OUT / "projects.md").write_text(projects_page(groups), encoding="utf-8")
    cv = cv_page(load(CV / "cv.yml"), load(CV / "publications.yml"), load(ROOT / "talks.yml"), groups)
    (OUT / "cv.md").write_text(cv, encoding="utf-8")


if __name__ == "__main__":
    main()
