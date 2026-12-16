"""Check the built site before and after CSS optimization, without external services."""

import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_page(browser, origin, path, width):
    page = browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
    page.goto(origin + path)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (path, width)
    assert page.locator("#navbar").is_visible()
    assert page.locator('link[href*="/assets/css/main.css?v="]').count() == 1
    if path == "/":
        assert page.locator(".intro").evaluate("e => getComputedStyle(e).display") == "grid"
        assert page.locator(".portrait img").evaluate("img => img.decode().then(() => img.naturalWidth > 0)")
        cards = page.locator(".directions a")
        assert cards.count() >= 2
        assert (cards.first.bounding_box()["y"] == cards.nth(1).bounding_box()["y"]) == (width > 700)
    if path == "/publications/":
        page.evaluate("""Promise.all([...document.querySelectorAll('.paper-preview img')].map(img => {
          img.loading = 'eager';
          return img.decode();
        }))""")
        papers = page.locator("ol.bibliography > li:visible")
        total = papers.count()
        page.locator(".topic-btn").nth(1).click()
        assert 0 < papers.count() < total
        page.locator("#paper-query").fill("no-such-paper-123456789")
        assert papers.count() == 0
        page.locator("#clear-filters").click()
        assert papers.count() == total
        button = page.get_by_role("button", name="BibTeX").first
        button.click()
        page.locator(".bibtex.open").first.wait_for(state="visible")
        button.click()
        page.locator(".bibtex.open").first.wait_for(state="hidden")
    sizes = page.evaluate("""() => [...document.querySelectorAll(
      '#navbar, .intro, .portrait, .directions a, .news, .topic-filter, .bibliography > li, .links'
    )].map(e => [e.offsetWidth, e.offsetHeight])""")
    assert not errors, (path, width, errors)
    page.close()
    return sizes


baseline = Path(sys.argv[1])
with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory="_site")) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    browser = pw.chromium.launch()
    layouts = {
        f"{path} at {width}px": check_page(browser, origin, path, width)
        for path in ("/", "/publications/", "/news/")
        for width in (390, 1440)
    }
    browser.close()
    server.shutdown()

if baseline.exists():
    original = json.loads(baseline.read_text())
    for key, dimensions in layouts.items():
        assert dimensions == original[key], f"CSS optimization changed layout on {key}"
    print("Production layout matches the original CSS at desktop and mobile widths.")
else:
    baseline.write_text(json.dumps(layouts))
    print("Saved original layout measurements.")
