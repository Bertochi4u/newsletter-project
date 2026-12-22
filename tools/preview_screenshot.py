"""Screenshot a rendered newsletter at desktop and mobile widths for QA.

Usage:
    python tools/preview_screenshot.py [newsletter.html]

Outputs .tmp/preview_desktop.png and .tmp/preview_mobile.png
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    html = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".tmp" / "newsletter.html"
    sizes = {"desktop": 800, "mobile": 375}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, width in sizes.items():
            page = browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
            page.goto(html.resolve().as_uri())
            out = ROOT / ".tmp" / f"preview_{name}.png"
            page.screenshot(path=str(out), full_page=True)
            print(f"Wrote {out}")
        browser.close()


if __name__ == "__main__":
    main()
