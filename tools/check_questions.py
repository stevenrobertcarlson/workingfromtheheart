#!/usr/bin/env python3
"""Check the question pages before a push.

Run from the repo root:  python3 tools/check_questions.py

Checks, for every page in questions/:
  - it has exactly 5 related-question links, none to itself, none duplicated
  - it is linked from at least 3 other question pages (inbound related links)
  - it is listed on the FAQ page (faq/index.html)
  - it is in sitemap.xml
  - every internal href on question, FAQ and home pages resolves to a file

Exits 1 if anything fails, so a failure is never missed.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://workingfromtheheart.com"
RELATED = 5
MIN_INBOUND = 3


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def related_links(html):
    m = re.search(r"<h2>Related questions</h2>\s*<ul[^>]*>(.*?)</ul>", html, re.S)
    if not m:
        return None
    return re.findall(r'href="/questions/([^/"]+)/"', m.group(1))


def resolves(href):
    path = href.split("#")[0].split("?")[0]
    if not path.startswith("/") or path.startswith("//"):
        return True
    p = os.path.join(ROOT, path.lstrip("/"))
    if path.endswith("/"):
        return os.path.isfile(os.path.join(p, "index.html"))
    return os.path.isfile(p) or os.path.isfile(os.path.join(p, "index.html"))


def main():
    slugs = sorted(
        d for d in os.listdir(os.path.join(ROOT, "questions"))
        if os.path.isfile(os.path.join(ROOT, "questions", d, "index.html"))
    )
    faq = read("faq/index.html")
    sitemap = read("sitemap.xml")
    problems = []
    inbound = {s: [] for s in slugs}

    for s in slugs:
        html = read(f"questions/{s}/index.html")
        links = related_links(html)
        if links is None:
            problems.append(f"{s}: no Related questions block")
            continue
        if len(links) != RELATED:
            problems.append(f"{s}: {len(links)} related links (needs {RELATED})")
        if s in links:
            problems.append(f"{s}: links to itself")
        if len(set(links)) != len(links):
            problems.append(f"{s}: duplicate related link")
        for t in links:
            if t not in inbound:
                problems.append(f"{s}: related link to missing page {t}")
            elif t != s:
                inbound[t].append(s)

    for s in slugs:
        n = len(set(inbound[s]))
        if n < MIN_INBOUND:
            problems.append(f"{s}: linked from {n} pages (needs {MIN_INBOUND})")
        if f'href="/questions/{s}/"' not in faq:
            problems.append(f"{s}: missing from the FAQ page")
        if f"<loc>{SITE}/questions/{s}/</loc>" not in sitemap:
            problems.append(f"{s}: missing from sitemap.xml")

    pages = ["index.html", "faq/index.html"] + [f"questions/{s}/index.html" for s in slugs]
    for p in pages:
        for href in re.findall(r'href="(/[^"]*)"', read(p)):
            if not resolves(href):
                problems.append(f"{p}: broken link {href}")

    print(f"{len(slugs)} question pages checked")
    for s in sorted(slugs, key=lambda x: len(set(inbound[x]))):
        print(f"  {len(set(inbound[s]))} inbound  {s}")
    if problems:
        print("\nPROBLEMS")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    print("\nAll checks passed")


if __name__ == "__main__":
    main()
