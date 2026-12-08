"""Save a deck's title slide as a talk thumbnail.

    uv run --with playwright scripts/deck_thumbnail.py 2026-11-cbias

writes images/talks/2026-11-cbias.jpg from the published napari-talks deck;
then set `image: images/talks/2026-11-cbias.jpg` on the talk in events.yml.
Uses the Edge already installed (channel="msedge"); on other systems
run `playwright install chromium` once and drop the channel.
"""
import sys
from playwright.sync_api import sync_playwright
deck = sys.argv[1]
url = f"https://timmonko.github.io/napari-talks/talks/{deck}/#/"
out = f"images/talks/{deck}.jpg"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(url); pg.wait_for_timeout(4000)
    pg.screenshot(path=out, type="jpeg", quality=80)
    b.close()
