#!/usr/bin/env python3
"""Update the homepage's weekly tiles from tools/weekly.json.

Usage, from the repo root:
  python3 tools/update_weekly.py [--release-thumb PATH] [--call-hero PATH]

tools/weekly.json holds, for each week:
  call:      title, date, excerpt (one short line), url
  release:   title, excerpt (one short line), thumb, url
             thumb = this week's Heartbeat thumbnail: a Vimeo thumbnail URL, or a local
             file given with --release-thumb (saved as assets/release-thumb.jpg)
  heartbeat: support_calls, releases (published posts in the Weekly Call Library and
             the Release Library), url
--release-thumb  a local Heartbeat thumbnail (1280x720); copied to assets/release-thumb.jpg
--call-hero      this week's call hero (1536x1024); cropped to 16:9 from the bottom,
                 so the title and date stay in frame, and saved as assets/call-hero.jpg
Then it rewrites the three tiles between their weekly markers in index.html and sets
today's date on the homepage's dateModified and its sitemap lastmod.
"""
import argparse, datetime, html, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

TILE = """<div style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:14px">
<a href="{url}" style="display:block"><img src="{img}" width="1280" height="720" alt="{alt}" style="width:100%;height:auto;aspect-ratio:16 / 9;object-fit:cover;border-radius:32px;display:block;border:1px solid #b0bec5"></a>
<h3 style="margin:6px 0 0;font-size:24px;font-weight:600;line-height:1.3;color:#0f4c5c"><a href="{url}" style="color:inherit;text-decoration:none">{heading}</a></h3>
<p style="margin:0;font-size:19px;color:#555">{boiler}</p>
<p style="margin:0;font-size:19px">{excerpt}</p>
<a class="card-link" href="{url}" style="margin-top:auto;padding:8px 0;color:#0f4c5c;font-weight:600">{cta}</a>
</div>"""

HEARTBEAT = """<div style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:14px">
<a href="{url}" style="display:block"><img src="/assets/heartbeat-shot.jpg" width="1280" height="720" alt="The Heartbeat member library" style="width:100%;height:auto;aspect-ratio:16 / 9;object-fit:cover;border-radius:32px;display:block;border:1px solid #b0bec5"></a>
<h3 style="margin:6px 0 0;font-size:24px;font-weight:600;line-height:1.3;color:#0f4c5c"><a href="{url}" style="color:inherit;text-decoration:none">Heartbeat</a></h3>
<p style="margin:0;font-size:19px;color:#555">The member library, for the days between Fridays.</p>
<p style="margin:0;font-size:19px">Currently <strong>{calls} support calls</strong> and <strong>{releases} releases</strong>.</p>
<a class="card-link" href="{url}" style="margin-top:auto;padding:8px 0;color:#0f4c5c;font-weight:600">About Heartbeat</a>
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
        url=e(call["url"]), img=f"/assets/call-hero.jpg?v={call['date']}",
        alt=e(f"Weekly Live Call, {full}: {call['title']}"),
        heading="A support call every Friday",
        boiler="Come live and let go of what's weighing on you, with the group.",
        excerpt=f"This week: <strong>{e(call['title'])}</strong>. {e(call['excerpt'])}",
        cta="Get the link")
    if a.release_thumb:
        rel_img = f"/assets/release-thumb.jpg?v={datetime.date.today().isoformat()}"
    elif rel.get("thumb", "").startswith("https://"):
        rel_img = rel["thumb"]
    else:
        rel_img = f"/assets/release-thumb.jpg?v={datetime.date.today().isoformat()}"
    rel_html = TILE.format(
        url=e(rel["url"]), img=e(rel_img),
        alt=e(f"Guided release: {rel['title']}"),
        heading="A release every Tuesday",
        boiler="A short guided release in your inbox, to let one thing go.",
        excerpt=f"This week: <strong>{e(rel['title'])}</strong>. {e(rel['excerpt'])}",
        cta="Get this week's release")
    hb = data["heartbeat"]
    hb_html = HEARTBEAT.format(
        url=e(hb["url"]), calls=int(hb["support_calls"]), releases=int(hb["releases"]))

    idx = ROOT / "index.html"
    t = idx.read_text()
    t = replace_block(t, "call", call_html)
    t = replace_block(t, "release", rel_html)
    t = replace_block(t, "heartbeat", hb_html)
    today = datetime.date.today().isoformat()
    t = re.sub(r'("@id": "https://workingfromtheheart.com/", .*?"dateModified": ")\d{4}-\d{2}-\d{2}',
               lambda m: m.group(1) + today, t, count=1)
    idx.write_text(t)

    sm = ROOT / "sitemap.xml"
    s = sm.read_text()
    s = re.sub(r"(<loc>https://workingfromtheheart.com/</loc><lastmod>)\d{4}-\d{2}-\d{2}",
               lambda m: m.group(1) + today, s, count=1)
    sm.write_text(s)
    print(f"Updated: call '{call['title']}' ({full}), release '{rel['title']}', "
          f"Heartbeat {hb['support_calls']} calls / {hb['releases']} releases, dated {today}")


if __name__ == "__main__":
    main()
