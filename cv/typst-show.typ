// The CV's PDF layout. Replaces Quarto's typst-show.typ partial (see
// `template-partials` in cv.qmd), so the CV gets its own title block and
// styles instead of Quarto's article template. Colours come from the theme's
// brand (brand-color, defined by Quarto before this runs).
//
// build_cv.py wraps each entry in #cv-entry, its first line in #cv-row and
// its details in #cv-detail (raw Typst in the Markdown; the HTML page ignores it).

#let cv-color(name, fallback) = brand-color.at(name, default: fallback)
#let cv-ink = cv-color("ink-light", rgb("#1e1e21"))
#let cv-muted = cv-color("muted-light", rgb("#5c5c5c"))
#let cv-accent = cv-color("accent-light", rgb("#564c69"))
#let cv-link = cv-color("link-light", rgb("#0074b8"))
#let cv-rule = rgb("#d6d3d1")

// one CV entry; never split across pages
#let cv-entry(body) = block(breakable: false, width: 100%, inset: (bottom: 0.45em), body)
// its first line: the title, and the date in a right-hand column
#let cv-row(title, date) = grid(
  columns: (1fr, auto),
  column-gutter: 1.2em,
  title,
  align(right, text(fill: cv-muted, size: 0.92em, date)),
)
#let cv-detail(body) = text(fill: cv-muted, size: 0.95em, body)

// The open-source work's cards (projects.yml), three to a row, as on the
// Projects page: title, a sentence, and the repos as small mono links.
#let cv-card(title, body, repos) = stack(
  spacing: 0.45em,
  text(weight: 600, title),
  text(size: 0.9em, body),
  if repos.len() > 0 {
    set text(font: ("IBM Plex Mono", "DejaVu Sans Mono"), size: 0.74em)
    // box: a repo name never breaks across lines
    repos.map(((name, url)) => box(link(url, name))).join(h(0.7em))
  },
)
#let cv-cards(..cards) = block(above: 0.6em, grid(
  columns: (1fr, 1fr, 1fr),
  column-gutter: 0.5em,
  row-gutter: 0.5em,
  inset: (x: 0.6em, y: 0.55em),
  fill: rgb("#f6f5f8"),
  stroke: 0.5pt + cv-rule,
  ..cards.pos(),
))

#let cv-layout(title: none, subtitle: none, doc) = {
  set page(
    fill: white,
    numbering: none,
    footer: context {
      set text(size: 8pt, fill: cv-muted)
      [Timothy R. Monko · CV]
      h(1fr)
      counter(page).display("1 / 1", both: true)
    },
  )
  set text(font: ("IBM Plex Sans",), size: 9.5pt, fill: cv-ink, lang: "en")
  set par(leading: 0.5em, spacing: 0.55em, justify: false)
  set strong(delta: 200)
  show link: set text(fill: cv-link)
  set list(indent: 0.2em, body-indent: 0.55em, spacing: 0.4em, marker: text(fill: cv-muted)[•])
  set enum(indent: 0em, body-indent: 0.6em, spacing: 0.7em, numbering: n => text(fill: cv-muted, size: 0.9em)[#n.])

  // Section headings: small caps in the accent colour with a rule. sticky
  // keeps a heading on the page of the entry that follows it.
  show heading: it => block(sticky: true, width: 100%, above: 1.6em, below: 0.9em, {
    set text(size: 10pt, weight: 600, fill: cv-accent, tracking: 0.08em)
    upper(it.body)
    box(width: 1fr, inset: (left: 0.6em), line(length: 100%, stroke: 0.6pt + cv-rule))
  })

  // Title block: name, role, then the links paragraph that opens the body
  block(below: 0.5em, {
    text(size: 22pt, weight: 600, tracking: -0.01em)[#title]
    if subtitle != none {
      linebreak()
      v(0.15em)
      text(size: 11pt, fill: cv-accent)[#subtitle]
    }
  })
  doc
}

#show: doc => cv-layout(
$if(title)$
  title: [$title$],
$endif$
$if(subtitle)$
  subtitle: [$subtitle$],
$endif$
  doc,
)
