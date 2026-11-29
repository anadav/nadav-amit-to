#!/usr/bin/env python3
"""Generate the nadav.amit.to -> nadav.amit.zone redirect site.

nadav.amit.to is the old address of Nadav Amit's site. GitHub Pages serves
this repo there (free HTTPS), and every page forwards to the same page on
https://nadav.amit.zone. GitHub Pages cannot send HTTP 301s, so each page
uses an instant meta refresh plus a canonical link, which Google treats as
a permanent redirect.

  - one page per URL in the live sitemap of nadav.amit.zone (same path),
  - one page per address of the old Google Sites site (OLD_SITE below),
  - 404.html: any other path goes to the same path on nadav.amit.zone.

Re-run after pages are added to the site:  ./generate.py && git commit -a
Standard library only.
"""
import html
import re
import shutil
import urllib.request
from pathlib import Path

NEW = "https://nadav.amit.zone"
# The google-site-verification tag in both templates proves Search Console
# ownership of https://nadav.amit.to/. Keep it:
# Google re-checks it, and the property is unverified once it disappears.
OUT = Path(__file__).resolve().parent / "docs"  # GitHub Pages source: main, /docs

# The old Google Sites site (seen in the Wayback Machine) -> its new home.
OLD_SITE = {
    "/home": "/",
    "/papers": "/publications.html",
    "/papers/tlb": "/publications.html",
    "/publications": "/publications.html",
    "/articles": "/publications.html",
    "/community-service": "/service.html",
    "/cv": "/assets/nadav-amit-cv.pdf",
    "/links": "/",
    "/technical": "/",
}

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="WnGQtQ1svFbbb7xkz7PIkqCvOI2Yjf1ZDjmcQPDRvAk">
<title>Moved to nadav.amit.zone</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
<script>location.replace({js} + location.hash);</script>
</head>
<body>
<p>This page has moved to <a href="{url}">{url}</a>.</p>
</body>
</html>
"""

FALLBACK = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="WnGQtQ1svFbbb7xkz7PIkqCvOI2Yjf1ZDjmcQPDRvAk">
<title>Moved to nadav.amit.zone</title>
<script>location.replace("{new}" + location.pathname + location.search + location.hash);</script>
<meta http-equiv="refresh" content="0; url={new}/">
</head>
<body>
<p>This site has moved to <a href="{new}/">{new}</a>.</p>
</body>
</html>
"""


def page(target_path: str) -> str:
    url = NEW + target_path
    return PAGE.format(url=html.escape(url, quote=True),
                       js='"' + url.replace("\\", "\\\\").replace('"', '\\"') + '"')


def out_file(path: str) -> Path:
    """URL path -> file under docs/ ("/" and "/dir" become .../index.html)."""
    rel = path.strip("/")
    if not rel:
        return OUT / "index.html"
    if rel.endswith(".html"):
        return OUT / rel
    return OUT / rel / "index.html"


def main() -> None:
    with urllib.request.urlopen(NEW + "/sitemap.xml", timeout=30) as r:
        sitemap = r.read().decode("utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    if not locs:
        raise SystemExit("sitemap has no <loc> entries -- refusing to write an empty site")

    pages = {}
    for loc in locs:
        if not loc.startswith(NEW + "/"):
            raise SystemExit(f"unexpected sitemap URL: {loc}")
        path = loc[len(NEW):]
        pages[path] = path
    pages.update(OLD_SITE)

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for path, target in sorted(pages.items()):
        f = out_file(path)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(page(target), encoding="utf-8")
    (OUT / "404.html").write_text(FALLBACK.format(new=NEW), encoding="utf-8")
    (OUT / "CNAME").write_text("nadav.amit.to\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    # Search Console's file verification of https://nadav.amit.to/ -- keep it.
    (OUT / "googledc411b83ff7c28cf.html").write_text(
        "google-site-verification: googledc411b83ff7c28cf.html", encoding="utf-8")
    print(f"wrote {len(pages)} redirect pages ({len(locs)} from the sitemap, "
          f"{len(OLD_SITE)} old Google Sites addresses) + 404.html")


if __name__ == "__main__":
    main()
