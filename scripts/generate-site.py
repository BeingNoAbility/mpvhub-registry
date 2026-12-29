#!/usr/bin/env python3
"""Generate the static read-only public mpvhub Registry Storefront (M3 #5)
into dist/pages/index.html + dist/pages/v1/catalog.json.

Zero external JS/CSS frameworks, zero build step, strict DOM textContent XSS-safe
(zero innerHTML), warm paper light / cinema dark themes, bilingual EN / 简体中文,
starter packs featured first, consumer-first catalog ordering, and OS-aware download CTA.
"""

import argparse
import gzip
import json
import os
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parent / "site"
CSS_PLACEHOLDER = "/* __STOREFRONT_CSS__ */"
JS_PLACEHOLDER = "/* __STOREFRONT_JS__ */"
TEMPLATE_FILE = "template.html"
CSS_FILE = "storefront.css"
JS_FILES = (
    "storefront-i18n.js",
    "storefront-modal.js",
    "storefront-app.js",
)


def load_site_asset(site_dir: Path, filename: str) -> str:
    """Read a UTF-8 site template/asset file from scripts/site."""
    asset_path = site_dir / filename
    if not asset_path.is_file():
        raise FileNotFoundError(f"Missing required site asset: {asset_path}")
    return asset_path.read_text(encoding="utf-8")


def indent_block(content: str, prefix: str = "    ") -> str:
    """Indent non-empty lines so injected CSS/JS aligns cleanly inside HTML tags."""
    lines = content.rstrip("\n").splitlines()
    return "\n".join(f"{prefix}{line}" if line else "" for line in lines)


def build_html(site_dir: Path = SITE_DIR) -> str:
    """Assemble the single-file storefront HTML from scripts/site/ assets."""
    template = load_site_asset(site_dir, TEMPLATE_FILE)
    if CSS_PLACEHOLDER not in template:
        raise ValueError(f"{TEMPLATE_FILE} is missing placeholder {CSS_PLACEHOLDER!r}")
    if JS_PLACEHOLDER not in template:
        raise ValueError(f"{TEMPLATE_FILE} is missing placeholder {JS_PLACEHOLDER!r}")

    css_text = load_site_asset(site_dir, CSS_FILE)
    if "</style>" in css_text.lower():
        raise ValueError(f"{CSS_FILE} must not contain a closing </style> tag")

    js_parts = [load_site_asset(site_dir, name).strip("\n") for name in JS_FILES]
    combined_js = "\n\n".join(js_parts)
    if "</script>" in combined_js.lower():
        raise ValueError("Storefront JS assets must not contain a closing </script> tag")

    html = template.replace(CSS_PLACEHOLDER, indent_block(css_text, "    "), 1)
    html = html.replace(JS_PLACEHOLDER, indent_block(combined_js, "    "), 1)
    return html


def build_catalog_doc(idx: dict, sig: dict) -> dict:
    """Build the public v1/catalog.json payload from index and optional signature data."""
    return {
        "formatVersion": idx.get("formatVersion", 1),
        "serial": idx.get("serial", 1),
        "generatedAt": idx.get("generatedAt", 0),
        "signature": {
            "serial": sig.get("serial"),
            "generatedAt": sig.get("generatedAt"),
            "expiresAt": sig.get("expiresAt"),
            "keyIds": [s.get("keyId") for s in sig.get("signatures", []) if s.get("keyId")],
        },
        "packages": idx.get("packages", []),
        "recipes": idx.get("recipes", []),
    }


def generate_site(
    index_gz: str | os.PathLike[str],
    out_dir: str | os.PathLike[str],
    sig_json: str = "",
    site_dir: Path = SITE_DIR,
) -> dict:
    """Generate dist/pages/index.html, v1/catalog.json, and .nojekyll."""
    with open(index_gz, "rb") as fh:
        idx = json.loads(gzip.decompress(fh.read()).decode("utf-8"))

    sig: dict = {}
    if sig_json and os.path.isfile(sig_json):
        with open(sig_json, encoding="utf-8") as fh:
            sig = json.load(fh)

    catalog_doc = build_catalog_doc(idx, sig)
    html = build_html(site_dir=site_dir)

    out_path = Path(out_dir)
    (out_path / "v1").mkdir(parents=True, exist_ok=True)
    with open(out_path / "v1" / "catalog.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(catalog_doc, fh, ensure_ascii=False, indent=2)
    with open(out_path / "index.html", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    with open(out_path / ".nojekyll", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("")
    return catalog_doc


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate static public mpvhub Registry Explorer pages")
    ap.add_argument("--index-gz", required=True, help="Path to signed v1/index.v1.json.gz")
    ap.add_argument("--sig-json", default="", help="Optional path to v1/index.v1.sig.json")
    ap.add_argument("--out-dir", required=True, help="Output pages root directory (e.g. dist/pages)")
    args = ap.parse_args()

    catalog_doc = generate_site(
        index_gz=args.index_gz,
        out_dir=args.out_dir,
        sig_json=args.sig_json,
    )
    print(
        f"OK: generated static registry site "
        f"({len(catalog_doc['packages'])} packages, {len(catalog_doc['recipes'])} recipes) -> {args.out_dir}"
    )


if __name__ == "__main__":
    main()
