# timmonko.github.io

Tim Monko's site: <https://timmonko.github.io>. Quarto, with
[napari-quarto-theme](https://github.com/TimMonko/napari-quarto-theme).

```sh
pixi run preview    # live preview
pixi run render     # what CI runs
pixi run reminder   # what might belong on the site (the monthly issue)
pixi run theme v0.2.0  # install a theme release locally
```

- **About**: `index.qmd`
- **Talks**: add an entry to `talks.yml` (fields at the top of the file);
  `talks.ejs` draws the cards. A talk without a video can show its deck's
  title slide: `uv run --with playwright scripts/deck_thumbnail.py <deck>`.
- **Writing**: add an entry to `writing.yml`.
- **Projects**: `projects.qmd`

CI (`publish.yml`) installs the latest theme release before rendering, so the
committed `_extensions/` copy is only for local previews. `reminder.yml` opens
a "Site check" issue on the 1st of each month when there is something new.
