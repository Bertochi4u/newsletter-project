"""Render a newsletter from content JSON + brand config into email-safe HTML.

Usage:
    python tools/render_newsletter.py [content.json] [out.html] [--cid]

Defaults: .tmp/content.json -> .tmp/newsletter.html (preview, local images)
--cid: for Gmail drafts. Images become cid:attN inline attachments; writes
.tmp/newsletter_cid.html and .tmp/attachments.json (the Gmail connector strips remote <img>).
Also writes a plain-text fallback next to the HTML (.txt) and warns if the
HTML exceeds Gmail's ~102KB clipping limit.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from premailer import transform

ROOT = Path(__file__).resolve().parent.parent
GMAIL_CLIP_BYTES = 102 * 1024
REQUIRED = ["subject", "preheader", "date", "kicker", "title", "intro", "sections", "sources"]


def validate(content: dict) -> None:
    missing = [k for k in REQUIRED if k not in content]
    if missing:
        sys.exit(f"content.json is missing required keys: {', '.join(missing)}")
    if not content["sources"]:
        sys.exit("content.json needs at least one source (every issue must cite sources).")
    for i, sec in enumerate(content["sections"]):
        img = sec.get("image")
        if img and not img.get("alt"):
            sys.exit(f"Section {i} image is missing alt text.")


def to_plain_text(content: dict) -> str:
    strip = lambda s: re.sub(r"<[^>]+>", "", s)
    lines = [content["title"], "=" * len(content["title"]), "", content["intro"], ""]
    for sec in content["sections"]:
        lines += [sec["heading"].upper(), ""]
        lines += [strip(p) + "\n" for p in sec.get("paragraphs", [])]
        lines += [f"- {strip(b)}" for b in sec.get("bullets", [])]
        lines.append("")
    if content.get("takeaways"):
        lines += ["KEY TAKEAWAYS", ""] + [f"- {t}" for t in content["takeaways"]] + [""]
    lines += ["SOURCES"] + [f"{i}. {s['title']} - {s['url']}" for i, s in enumerate(content["sources"], 1)]
    return "\n".join(lines)


def main() -> None:
    cid_mode = "--cid" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    content_path = Path(args[0]) if len(args) > 0 else ROOT / ".tmp" / "content.json"
    default_out = "newsletter_cid.html" if cid_mode else "newsletter.html"
    out_path = Path(args[1]) if len(args) > 1 else ROOT / ".tmp" / default_out
    content = json.loads(content_path.read_text(encoding="utf-8"))
    brand = json.loads((ROOT / "config" / "brand.json").read_text(encoding="utf-8"))
    validate(content)

    # Image sources: hosted URLs when available (.tmp/image_urls.json from
    # upload_images.py), otherwise local file URIs so previews still work.
    # Local URIs are NOT valid for real emails; the warning below flags that.
    urls_path = ROOT / ".tmp" / "image_urls.json"
    hosted = json.loads(urls_path.read_text(encoding="utf-8")) if urls_path.exists() else {}
    local_used = []

    # --cid mode (for Gmail drafts): the Gmail connector strips remote <img> tags,
    # so images become inline attachments referenced as cid:attN. The manifest
    # .tmp/attachments.json lists them in attachment order (logo first).
    attachments: list[dict] = []

    def resolve(file_rel: str) -> str:
        if cid_mode:
            for i, a in enumerate(attachments):
                if a["rel"] == file_rel:
                    return f"cid:att{i}"
            path = ROOT / file_rel
            if not path.exists():
                sys.exit(f"Missing image file: {path}")
            attachments.append({
                "rel": file_rel,
                "filename": path.name,
                "path": path.resolve().as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "mimeType": "image/png",
            })
            return f"cid:att{len(attachments) - 1}"
        if file_rel in hosted:
            return hosted[file_rel]
        local_used.append(file_rel)
        return (ROOT / file_rel).resolve().as_uri()

    logo_src = resolve(brand["logo_file"]) if cid_mode else (
        brand["logo_url"] or hosted.get(brand["logo_file"]) or resolve(brand["logo_file"]))
    for sec in content["sections"]:
        img = sec.get("image")
        if img:
            img["src"] = img.get("url") or resolve(img["file"])

    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        autoescape=select_autoescape(["html", "j2"]),
    )
    html = env.get_template("newsletter.html.j2").render(c=content, b=brand, logo_src=logo_src)
    html = transform(html, remove_classes=False, keep_style_tags=True, disable_validation=True)

    # premailer drops the DOCTYPE and strips !important inside @media blocks.
    # Mobile overrides need !important to beat inlined styles, so restore both.
    def add_important(m: re.Match) -> str:
        body = re.sub(r"([a-z-]+\s*:\s*[^;{}!]+?)\s*;", r"\1 !important;", m.group(2))
        return m.group(1) + body + m.group(3)

    html = re.sub(r"(@media[^{]*\{)(.*?)(\n\s*\}\s*</style>)", add_important, html, flags=re.S)
    if not html.lstrip().lower().startswith("<!doctype"):
        html = "<!DOCTYPE html>\n" + html

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    out_path.with_suffix(".txt").write_text(to_plain_text(content), encoding="utf-8")

    size = len(html.encode("utf-8"))
    print(f"Wrote {out_path} ({size/1024:.1f} KB)")
    if cid_mode:
        manifest = ROOT / ".tmp" / "attachments.json"
        manifest.write_text(json.dumps(attachments, indent=2), encoding="utf-8")
        print(f"Wrote {manifest} ({len(attachments)} inline attachments, in order)")
    elif local_used or logo_src.startswith("file:"):
        print("NOTE: local image paths in use (preview only). For a Gmail draft re-run with --cid.")
    if size > GMAIL_CLIP_BYTES:
        print("WARNING: exceeds ~102KB; Gmail will clip this email. Trim content.")


if __name__ == "__main__":
    main()
