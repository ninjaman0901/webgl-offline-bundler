# webgl-offline-bundler

Zero-dependency Python CLI to verify WebGL / Vite static builds, inline standalone offline HTML pages (with safe `</script>` escaping and optional base64 audio blobs), and package atomic ZIP share archives with embedded SHA-256 manifests.

## Quick Start

```bash
pip install -e .

# Verify a built dist/ directory and check for leaked ../src/ references
webgl-offline-bundler verify ./dist --entry index.html

# Pack dist/ atomically into a shareable ZIP with manifest.sha256.json
webgl-offline-bundler pack --dist ./dist --output ./game-share.zip --prefix my-game

# Inline CSS + JS into a single standalone offline HTML file
webgl-offline-bundler inline --html ./index.html --js ./app.iife.js --css ./app.css --output ./offline.html
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## 中文简介

零依赖的 WebGL / Vite 离线打包与发布校验工具：自动检查入口文件与 `../src/` 泄露，支持把 CSS/JS/音频内联成单文件离线 HTML，并以原子写入方式生成附带 `manifest.sha256.json` 的分享 ZIP 包。

## License

MIT — see [LICENSE](LICENSE).
