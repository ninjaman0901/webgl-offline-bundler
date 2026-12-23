#!/usr/bin/env python3
"""CLI for webgl-offline-bundler."""
from __future__ import annotations

import argparse
from pathlib import Path

from .bundler import bundle_single_html, create_share_zip, verify_dist


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="webgl-offline-bundler", description="Verify and bundle static WebGL builds.")
    sub = parser.add_subparsers(dest="command", required=True)

    v = sub.add_parser("verify", help="Verify a built dist directory.")
    v.add_argument("dist", type=Path)
    v.add_argument("--entry", action="append", default=["index.html"])

    p = sub.add_parser("pack", help="Verify dist and create an atomic ZIP share bundle.")
    p.add_argument("--dist", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--prefix", default="app")
    p.add_argument("--entry", action="append", default=["index.html"])

    h = sub.add_parser("inline", help="Inline CSS/JS into a standalone offline HTML file.")
    h.add_argument("--html", type=Path, required=True)
    h.add_argument("--js", type=Path, required=True)
    h.add_argument("--css", type=Path)
    h.add_argument("--output", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.command == "verify":
        manifest = verify_dist(args.dist, required_entries=tuple(args.entry))
        print(f"Verified {len(manifest)} files in {args.dist}")
        return 0
    if args.command == "pack":
        manifest = create_share_zip(
            dist_dir=args.dist,
            output_zip=args.output,
            required_entries=tuple(args.entry),
            archive_prefix=args.prefix,
        )
        print(f"Packed {len(manifest)} files into {args.output}")
        return 0
    if args.command == "inline":
        bundle_single_html(html_path=args.html, js_path=args.js, css_path=args.css, output_path=args.output)
        print(f"Wrote standalone HTML: {args.output}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
