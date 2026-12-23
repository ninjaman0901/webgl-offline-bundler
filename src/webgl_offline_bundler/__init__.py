"""Verify and bundle static WebGL/Vite builds for offline distribution."""

from .bundler import bundle_single_html, create_share_zip, verify_dist

__all__ = ["bundle_single_html", "create_share_zip", "verify_dist"]
__version__ = "0.1.0"
