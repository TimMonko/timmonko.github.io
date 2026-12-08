# timmonko.github.io

Tim Monko's site: <https://timmonko.github.io>. Quarto, with
[napari-quarto-theme](https://github.com/TimMonko/napari-quarto-theme).

```sh
pixi run preview    # live preview
pixi run render     # what CI runs
pixi run reminder   # what might belong on the site (the monthly issue)
pixi run cv-check   # fact-check the CV: DOIs vs Crossref, missing papers, broken links
pixi run theme v0.2.0  # install a theme release locally
```

- **About**: `index.qmd`
- **Events** (talks, workshops, hackathons, other): add an entry to `events.yml` (fields at the top of the file);
  `events.ejs` draws the cards. A talk without a video can show its deck's
  title slide: `uv run --with playwright scripts/deck_thumbnail.py <deck>`.
- **Writing**: add an entry to `writing.yml`.
- **Projects**: edit `projects.yml` (groups of cards, with their repos).
- **CV** (`cv.qmd`, page and PDF): data in `cv/cv.yml` and
  `cv/publications.yml`; talks, workshops and hackathons come from
  `events.yml`, so each lands on both. `scripts/build.py` writes
  `_generated/` (gitignored) before each render; `cv/typst-show.typ` is the
  PDF's layout. The repo is public: no phone number in `cv/`.

CI (`publish.yml`) installs the latest theme release before rendering, so the
committed `_extensions/` copy is only for local previews. `reminder.yml` opens
a "Site check" issue on the 1st of each month when there is something new,
including anything the CV check flags.
