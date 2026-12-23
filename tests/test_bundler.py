"""Unit tests for webgl_offline_bundler."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from webgl_offline_bundler.bundler import bundle_single_html, create_share_zip, verify_dist


class TestBundler(unittest.TestCase):
    def test_verify_detects_dev_src_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            dist.mkdir()
            (dist / "index.html").write_text('<script src="../src/main.ts"></script>', encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_dist(dist)

    def test_inline_html_and_pack_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            html = base / "index.html"
            js = base / "app.js"
            css = base / "app.css"
            out_html = base / "standalone.html"
            html.write_text('<html><head></head><body><script type="module" src="./app.js"></script></body></html>', encoding="utf-8")
            js.write_text('console.log("</script>");', encoding="utf-8")
            css.write_text("body{margin:0}", encoding="utf-8")

            bundle_single_html(html_path=html, js_path=js, css_path=css, output_path=out_html)
            text = out_html.read_text(encoding="utf-8")
            self.assertIn("body{margin:0}", text)
            self.assertIn("<\\/script>", text)

            dist = base / "dist"
            dist.mkdir()
            (dist / "index.html").write_text(text, encoding="utf-8")
            zip_out = base / "share.zip"
            manifest = create_share_zip(dist_dir=dist, output_zip=zip_out, archive_prefix="demo")
            self.assertIn("index.html", manifest)
            with ZipFile(zip_out) as zf:
                embedded = json.loads(zf.read("demo/manifest.sha256.json").decode("utf-8"))
                self.assertEqual(embedded["index.html"]["sha256"], manifest["index.html"]["sha256"])


if __name__ == "__main__":
    unittest.main()
