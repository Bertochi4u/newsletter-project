"""Upload newsletter images to a public host and record their URLs.

Usage:
    python tools/upload_images.py <issue-slug> [content.json]

Uploads the logo (brand.json "logo_file") and every section image "file" in
content.json. Writes .tmp/image_urls.json mapping local relative path -> public URL,
which render_newsletter.py picks up automatically.

Host is chosen with IMAGE_HOST in .env (default: r2). To switch hosts, add a
function to PROVIDERS below that takes (local_path, key) and returns a public URL.
NEVER delete old uploads: already-sent emails keep pointing at those URLs.

R2 env vars: R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET,
R2_PUBLIC_BASE_URL (the bucket's public r2.dev or custom-domain URL, no trailing slash).
"""
import json
import mimetypes
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def upload_r2(local: Path, key: str) -> str:
    import boto3

    need = ["R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_PUBLIC_BASE_URL"]
    missing = [n for n in need if not os.getenv(n)]
    if missing:
        sys.exit(f"Missing .env values for R2: {', '.join(missing)}")
    client = boto3.client(
        "s3",
        endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    )
    client.upload_file(
        str(local), os.environ["R2_BUCKET"], key,
        ExtraArgs={
            "ContentType": mimetypes.guess_type(local.name)[0] or "image/png",
            "CacheControl": "public, max-age=31536000, immutable",
        },
    )
    return f"{os.environ['R2_PUBLIC_BASE_URL'].rstrip('/')}/{key}"


PROVIDERS = {"r2": upload_r2}


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: python tools/upload_images.py <issue-slug> [content.json]")
    slug = sys.argv[1]
    content_path = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / ".tmp" / "content.json"
    content = json.loads(content_path.read_text(encoding="utf-8"))
    brand = json.loads((ROOT / "config" / "brand.json").read_text(encoding="utf-8"))

    host = os.getenv("IMAGE_HOST", "r2").lower()
    if host not in PROVIDERS:
        sys.exit(f"Unknown IMAGE_HOST '{host}'. Available: {', '.join(PROVIDERS)}")
    upload = PROVIDERS[host]

    urls_path = ROOT / ".tmp" / "image_urls.json"
    urls = json.loads(urls_path.read_text(encoding="utf-8")) if urls_path.exists() else {}

    jobs = {brand["logo_file"]: "brand/logo.png"}
    for sec in content["sections"]:
        f = (sec.get("image") or {}).get("file")
        if f:
            jobs[f] = f"issues/{slug}/{Path(f).name}"

    for rel, key in jobs.items():
        local = ROOT / rel
        if not local.exists():
            sys.exit(f"Missing file: {local}")
        urls[rel] = upload(local, key)
        print(f"{rel} -> {urls[rel]}")

    urls_path.write_text(json.dumps(urls, indent=2), encoding="utf-8")
    print(f"Wrote {urls_path}")


if __name__ == "__main__":
    main()
