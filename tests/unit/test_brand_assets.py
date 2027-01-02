"""Fail closed on unexpected export contents. Only a reviewed digest can unlock delivery."""

import hashlib
import json
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[2] / "src/spoolarchy/web"
APPROVED_MANIFEST_SHA256 = "eb40bcceb1e3c50b762f582148cfb4927627face552d59bbbf47fae1173de550"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_export(web: Path, approved: str | None) -> None:
    manifest = web / "brand/manifest.json"
    if not approved or not manifest.is_file() or digest(manifest) != approved:
        raise ValueError("missing or unapproved brand export")
    metadata = json.loads(manifest.read_text())
    for name in ("version", "generator_revision", "recipe", "redistribution"):
        if not isinstance(metadata.get(name), str) or not metadata[name].strip():
            raise ValueError("missing provenance")
    files = {
        path.relative_to(web).as_posix(): digest(path)
        for folder in ("brand", "fonts")
        for path in (web / folder).rglob("*")
        if path.is_file() and path != manifest
    }
    if files != metadata["sha256"] or not {"brand/NOTICE", "brand/tokens.css"} <= set(files):
        raise ValueError("export contents differ")
    css = (web / "brand/tokens.css").read_text()
    if "@import" in css.lower() or not (web / "brand/NOTICE").read_text().strip():
        raise ValueError("invalid CSS or notices")
    urls = re.findall(r"url\(\s*['\"]?([^'\")\s]+)", css, re.I)
    fonts = {name for name in files if name.startswith("fonts/")}
    if not fonts or set(urls) != {"../" + name for name in fonts}:
        raise ValueError("font references differ")


def test_brand_export_manifest() -> None:
    verify_export(WEB, APPROVED_MANIFEST_SHA256)
    with pytest.raises(ValueError, match="unapproved"):
        verify_export(WEB, None)


if __name__ == "__main__":
    verify_export(WEB, APPROVED_MANIFEST_SHA256)


def test_synthetic_export_integrity(tmp_path: Path) -> None:
    files = {
        "brand/NOTICE": "Synthetic fixture",
        "brand/tokens.css": "@font-face {src: url('../fonts/demo.woff2')}",
        "fonts/demo.woff2": "test",
    }
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
    manifest = tmp_path / "brand/manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "version": "test",
                "generator_revision": "test",
                "recipe": "test",
                "redistribution": "test",
                "sha256": {name: digest(tmp_path / name) for name in files},
            }
        )
    )
    approved = digest(manifest)
    verify_export(tmp_path, approved)
    (tmp_path / "fonts/demo.woff2").write_text("changed")
    with pytest.raises(ValueError, match="contents"):
        verify_export(tmp_path, approved)


def test_style_uses_exported_colors() -> None:
    css = (WEB / "style.css").read_text()
    assert not re.search(r"#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?|oklch|lab)\(", css, re.I)
