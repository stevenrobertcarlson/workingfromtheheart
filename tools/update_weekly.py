#!/usr/bin/env python3
"""Update the homepage's weekly tiles from tools/weekly.json.

Usage, from the repo root:
  python3 tools/update_weekly.py [--release-thumb PATH] [--call-hero PATH]

--release-thumb  this week's YouTube thumbnail (1280x720); copied to assets/release-thumb.jpg
--call-hero      this week's call hero (1536x1024); cropped to 16:9 from the bottom,
                 so the title and date stay in frame, and saved as assets/call-hero.jpg
Then it rewrites the two tiles between their weekly markers in index.html and sets
today's date on the homepage's dateModified and its sitemap lastmod.
"""
import argparse, datetime, html, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

TILE = """<div style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:14px">
<a href="{url}" style="display:block"><img src="{img}?v={ver}" width="1280" height="720" alt="{alt}" style="width:100%;height:auto;aspect-ratio:16 / 9;object-fit:cover;border-radius:32px;display:block;border:1px solid #b0bec5"></a>
<div style="font-size:16px;font-weight:600;color:#1c7c7d;letter-spacing:0.03em;margin-top:6px">{label}</div>
<h3 style="margin:0;font-size:20px;font-weight:600;line-height:1.3;color:#0f4c5c"><a href="{url}" style="color:inherit;text-decoration:none">{heading}</a></h3>
<p style="margin:0;font-size:20px">{line}</p>
<a class="card-link" href="{url}" style="margin-top:auto;padding:8px 0;color:#0f4c5c;font-weight:600">{cta}</a>
</div>"""


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}", f"{d.day} {MONTHS[d.month - 1]}"


def replace_block(text, name, new):
    pat = re.compile(rf"(<!-- weekly:{name}:start -->\n).*?(\n<!-- weekly:{name}:end -->)", re.S)
    if not pat.search(text):
        sys.exit(f"marker weekly:{name} not found in index.html")
    return pat.sub(lambda m: m.group(1) + new + m.group(2), text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release-thumb")
    ap.add_argument("--call-hero")
    a = ap.parse_args()
    data = json.loads((ROOT / "tools/weekly.json").read_text())
    rel, call = data["release"], data["call"]

    if a.release_thumb:
        shutil.copyfile(a.release_thumb, ROOT / "assets/release-thumb.jpg")
    if a.call_hero:
        from PIL import Image
        im = Image.open(a.call_hero).convert("RGB")
        w, h = im.size
        ch = round(w * 9 / 16)
        im.crop((0, h - ch, w, h)).resize((1280, 720), Image.LANCZOS).save(
            ROOT / "assets/call-hero.jpg", quality=85, optimize=True)

    full, short = long_date(call["date"])
    e = lambda s: html.escape(s, quote=False).replace('"', "&quot;")
    call_html = TILE.format(
        url=e(call["url"]), img="/assets/call-hero.jpg", ver=call["date"],
        alt=e(f"Weekly Live Call, {full}: {call['title']}"),
        label="FRIDAYS, 9 A.M. PACIFIC",
        heading=e(f"{short}: {call['title']}"),
        line="Get live support with what's weighing on you.", cta="Get the link")
    rel_ver = rel.get("version") or datetime.date.today().isoformat()
    rel_html = TILE.format(
        url=e(rel["url"]), img="/assets/release-thumb.jpg", ver=e(rel_ver),
        alt=e(f"Guided release: {rel['title']}"),
        label="TUESDAYS",
        heading=e(f"This week's release: {rel['title']}"),
        line="Let go of something with a short guided release.", cta="Get this week's")

    idx = ROOT / "index.html"
    t = idx.read_text()
    t = replace_block(t, "call", call_html)
    t = replace_block(t, "release", rel_html)
    today = datetime.date.today().isoformat()
    t = re.sub(r'("@id": "https://workingfromtheheart.com/", .*?"dateModified": ")\d{4}-\d{2}-\d{2}',
               lambda m: m.group(1) + today, t, count=1)
    idx.write_text(t)

    sm = ROOT / "sitemap.xml"
    s = sm.read_text()
    s = re.sub(r"(<loc>https://workingfromtheheart.com/</loc><lastmod>)\d{4}-\d{2}-\d{2}",
               lambda m: m.group(1) + today, s, count=1)
    sm.write_text(s)
    print(f"Updated: call '{call['title']}' ({full}), release '{rel['title']}', dated {today}")


if __name__ == "__main__":
    main()
