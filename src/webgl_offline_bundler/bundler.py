"""Core verification, HTML inlining, and atomic ZIP packaging routines."""
from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

FORBIDDEN_REF_PATTERNS = (
    re.compile(r"""(?:src|href)\s*=\s*["']\.\.?/src/""", re.IGNORECASE),
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def verify_dist(dist_dir: Path, *, required_entries: tuple[str, ...] = ("index.html",)) -> dict[str, dict]:
    """Validate that required entry points exist and no dev source paths leaked into HTML."""
    root = dist_dir.resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Distribution directory does not exist: {root}")

    for entry in required_entries:
        if not (root / entry).is_file():
            raise ValueError(f"Missing required entry point: {entry}")

    manifest: dict[str, dict] = {}
    for file_path in sorted(root.rglob("*")):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(root).as_posix()
        if file_path.suffix.lower() in {".html", ".htm"}:
            text = file_path.read_text(encoding="utf-8", errors="replace")
            for pattern in FORBIDDEN_REF_PATTERNS:
                if pattern.search(text):
                    raise ValueError(f"Dev source path leaked into built HTML: {rel}")
        manifest[rel] = {"size": file_path.stat().st_size, "sha256": _sha256_file(file_path)}
    return manifest


def bundle_single_html(
    *,
    html_path: Path,
    js_path: Path,
    output_path: Path,
    css_path: Path | None = None,
    audio_files: dict[str, Path] | None = None,
    audio_global: str = "__OFFLINE_AUDIO__",
) -> Path:
    """Inline CSS, JS, and optional base64 audio blobs into a standalone offline HTML file."""
    html = html_path.read_text(encoding="utf-8")
    js = js_path.read_text(encoding="utf-8").replace("</script", "<\\/script")

    if css_path is not None:
        css = css_path.read_text(encoding="utf-8")
        html = html.replace("</head>", f"<style>{css}</style>\n</head>", 1)

    audio_boot = ""
    if audio_files:
        encoded: dict[str, str] = {}
        for key, path in audio_files.items():
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            encoded[key] = f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"
        audio_boot = f"window.{audio_global}={json.dumps(encoded)};\n"

    script_block = f"<script>\n{audio_boot}{js}\n</script>"
    module_tag = re.search(r'<script\s+type="module"[^>]*></script>', html)
    if module_tag:
        html = html[: module_tag.start()] + script_block + html[module_tag.end() :]
    else:
        html = html.replace("</body>", f"{script_block}\n</body>", 1)

    if "../src/" in html:
        raise ValueError("Refusing to write offline HTML containing ../src/ references.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = output_path.with_suffix(output_path.suffix + ".tmp")
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(output_path)
    return output_path


def create_share_zip(
    *,
    dist_dir: Path,
    output_zip: Path,
    required_entries: tuple[str, ...] = ("index.html",),
    extra_files: dict[str, Path] | None = None,
    archive_prefix: str = "app",
    compresslevel: int = 2,
) -> dict[str, dict]:
    """Verify `dist_dir` and atomically write a ZIP archive with an embedded SHA-256 manifest."""
    manifest = verify_dist(dist_dir, required_entries=required_entries)
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = output_zip.with_suffix(output_zip.suffix + ".tmp")
    try:
        with ZipFile(tmp_zip, "w", ZIP_DEFLATED, compresslevel=compresslevel) as archive:
            for rel in manifest:
                archive.write(dist_dir / rel, f"{archive_prefix}/site/{rel}")
            if extra_files:
                for arc_name, src_path in extra_files.items():
                    archive.write(src_path, f"{archive_prefix}/{arc_name}")
            archive.writestr(
                f"{archive_prefix}/manifest.sha256.json",
                json.dumps(manifest, indent=2),
            )
        tmp_zip.replace(output_zip)
    except Exception:
        if tmp_zip.exists():
            tmp_zip.unlink()
        raise
    return manifest
