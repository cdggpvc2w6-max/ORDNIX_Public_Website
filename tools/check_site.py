#!/usr/bin/env python3
"""Offline check of the built site: every local link, image, video and #anchor resolves, ids are unique,
tags balance, and nothing points at a file that is not in the repository. Run after build_pages.py:

    python tools/check_site.py
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, unquote

SITE = Path(__file__).resolve().parents[1]
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
URL_ATTRS = {"href", "src", "poster", "data-full", "data-jpg"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.urls, self.stack, self.errors = [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for k, v in attrs:
            if k in URL_ATTRS and v:
                self.urls.append((tag, k, v))
            elif k == "srcset" and v:
                self.urls += [(tag, k, part.strip().split()[0]) for part in v.split(",")]
            elif k == "style" and v:
                self.urls += [(tag, "style", u) for u in re.findall(r"url\('([^']+)'\)", v)]
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
            return
        # implicit closes are legal for p/li only; anything else is a real imbalance
        while self.stack and self.stack[-1][0] in ("p", "li"):
            self.stack.pop()
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        else:
            self.errors.append(f"unexpected </{tag}> at line {self.getpos()[0]} (open: {self.stack[-1] if self.stack else None})")


def resolve(page_file, url):
    """Map a local URL to (file, fragment), or None for external / special URLs."""
    if re.match(r"^(https?:|mailto:|data:|javascript:)", url):
        return None
    path, frag = urldefrag(url)
    if page_file.name == "404.html" or path.startswith("/"):
        base = SITE
        path = path.lstrip("/")
    else:
        base = page_file.parent
    if not path:  # same-page fragment
        return page_file, frag
    target = (base / unquote(path)).resolve()
    if target.is_dir() or path.endswith("/"):
        target = target / "index.html"
    return target, frag


def main():
    pages = sorted(p for p in SITE.rglob("*.html") if "tools" not in p.parts and ".git" not in p.parts)
    parsed, problems, externals = {}, [], set()
    for p in pages:
        pg = Page()
        pg.feed(p.read_text(encoding="utf-8"))
        pg.close()
        parsed[p.resolve()] = pg
        for e in pg.errors:
            problems.append(f"{p.relative_to(SITE)}: {e}")
        unclosed = [t for t in pg.stack if t[0] not in ("p", "li", "html", "body", "head")]
        if unclosed:
            problems.append(f"{p.relative_to(SITE)}: unclosed {unclosed[:4]}")
        dup = {i for i in pg.ids if pg.ids.count(i) > 1}
        if dup:
            problems.append(f"{p.relative_to(SITE)}: duplicate ids {sorted(dup)}")
    checked = 0
    for p in pages:
        pg = parsed[p.resolve()]
        for tag, attr, url in pg.urls:
            r = resolve(p, url)
            if r is None:
                externals.add(url.split("?")[0])
                continue
            target, frag = r
            checked += 1
            if not target.exists():
                problems.append(f"{p.relative_to(SITE)}: <{tag} {attr}> -> missing {url}")
                continue
            if frag and target.suffix == ".html":
                tp = parsed.get(target)
                if tp is None or frag not in tp.ids:
                    problems.append(f"{p.relative_to(SITE)}: <{tag} {attr}> -> no #{frag} in {target.relative_to(SITE)}")
    # files site.js builds URLs for at runtime
    for f in ["assets/video/ordnix_trailer1_1080p.mp4", "assets/video/ordnix_trailer2_1080p.mp4",
              "assets/video/ordnix_trailer1_poster.jpg", "assets/video/ordnix_trailer2_poster.jpg",
              "assets/css/fonts.css", "CNAME", ".nojekyll", "robots.txt", "sitemap.xml", ".well-known/security.txt"]:
        if not (SITE / f).exists():
            problems.append(f"runtime asset missing: {f}")
    for f in re.findall(r"url\('\.\./fonts/([^']+)'\)", (SITE / "assets/css/fonts.css").read_text(encoding="utf-8")):
        if not (SITE / "assets/fonts" / f).exists():
            problems.append(f"fonts.css -> missing assets/fonts/{f}")
    print(f"{len(pages)} pages, {checked} local references checked, {len(externals)} distinct external URLs:")
    for u in sorted(externals):
        print("   ", u)
    if problems:
        print(f"\n{len(problems)} PROBLEM(S):")
        for x in problems:
            print("  -", x)
        sys.exit(1)
    print("\nALL CLEAR")


if __name__ == "__main__":
    main()
