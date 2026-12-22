"""Render logo SVGs to PNG (email clients need PNG, not SVG).

Usage: python tools/render_logo.py [size_px]    (default 512)

Outputs:
  assets/logo.png        from assets/logo.svg        (dark vault door, transparent corners; web/other use)
  assets/logo_email.png  from assets/logo_email.svg  (bright gold tile, fully opaque; used in emails)

Why a separate email logo: Gmail's dark mode inverts mostly-dark images (the black
vault turned white, even when opaque) but leaves bright opaque images alone.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
JOBS = [("logo.svg", "logo.png", True), ("logo_email.svg", "logo_email.png", False)]


def main() -> None:
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    clip = {"x": 0, "y": 0, "width": size, "height": size}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for svg_name, png_name, transparent in JOBS:
            svg = (ROOT / "assets" / svg_name).read_text(encoding="utf-8")
            svg = svg.replace('width="512" height="512"', f'width="{size}" height="{size}"')
            page = browser.new_page(viewport={"width": size, "height": size})
            page.set_content(f"<html><body style='margin:0;background:transparent'>{svg}</body></html>")
            out = ROOT / "assets" / png_name
            page.screenshot(path=str(out), omit_background=transparent, clip=clip)
            print(f"Wrote {out}")
        browser.close()


if __name__ == "__main__":
    main()
