"""
capture_dashboard_screenshots.py
Renders dashboard/index.html in headless Chromium and saves high-resolution PNG screenshots
into dashboard/screenshots/. These are screenshots of the HTML (Plotly) dashboard, not of a
Power BI / Tableau workbook.

Usage (from the project root):
    pip install playwright && python -m playwright install chromium
    python scripts/capture_dashboard_screenshots.py

The dashboard loads Plotly from a CDN, so an internet connection is required.
"""

import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "dashboard" / "index.html"
OUT = ROOT / "dashboard" / "screenshots"
VIEWPORT = {"width": 1600, "height": 1000}
SCALE = 2  # 3200 px wide images


def slug(text, fallback):
    s = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return (s or fallback)[:60]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    written = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport=VIEWPORT, device_scale_factor=SCALE)
        page = ctx.new_page()
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(HTML.as_uri(), wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(2500)

        has_tabs = page.evaluate("typeof switchTab === 'function'")
        if has_tabs:
            labels = page.evaluate(
                "[...document.querySelectorAll('[onclick^=\"switchTab\"]')]"
                ".map(e => e.textContent.trim())"
            )
            for i, label in enumerate(labels):
                page.evaluate(f"switchTab({i})")
                page.wait_for_timeout(1200)
                name = f"{i + 1:02d}_{slug(label, 'page')}.png"
                page.screenshot(path=str(OUT / name), full_page=True)
                written.append(name)
        else:
            page.screenshot(path=str(OUT / "00_full_page.png"), full_page=True)
            written.append("00_full_page.png")
            plots = page.query_selector_all(".js-plotly-plot")
            for i, el in enumerate(plots, start=1):
                title = page.evaluate(
                    "(e) => (e.layout && e.layout.title && (e.layout.title.text || e.layout.title)) || ''",
                    el,
                )
                if not isinstance(title, str):
                    title = ""
                title = re.sub(r"<[^>]+>", " ", title)
                el.scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                name = f"{i:02d}_{slug(title, 'chart')}.png"
                el.screenshot(path=str(OUT / name))
                written.append(name)
        browser.close()

    print(f"saved {len(written)} screenshots to {OUT}")
    for w in written:
        print("  ", w)
    if errors:
        print("CONSOLE ERRORS:", errors[:5])
        sys.exit(1)


if __name__ == "__main__":
    main()
