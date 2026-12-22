#!/usr/bin/env python3
"""Update the homepage's weekly tiles from tools/weekly.json.

Usage, from the repo root:
  python3 tools/update_weekly.py [--release-thumb PATH] [--call-hero PATH] [--support PATH]
  python3 tools/update_weekly.py --questions-only

tools/weekly.json holds, for each week:
  call:      title, date, excerpt, url
             notice (optional): {"after", "headline", "next"}. While call.date equals after, it replaces the topic on
             the home tile, question pages, Friday call page and support page, and the
             tile shows assets/call-notice.jpg. A new call.date switches it off by itself.
  release:   title, excerpt, thumb, url
             excerpt = the italic blurb under "This week:", about as long as the lede on the
             release landing page (20 to 25 words)
             thumb = this week's Heartbeat thumbnail: a Vimeo thumbnail URL, or a local
             file given with --release-thumb (saved as assets/release-thumb.jpg)
  heartbeat: support_calls, releases (published posts in the Weekly Call Library and
             the Release Library), url
--release-thumb  a local Heartbeat thumbnail (1280x720); copied to assets/release-thumb.jpg
--call-hero      this week's call hero (1536x1024); cropped to 16:9 from the bottom,
                 so the title and date stay in frame, and saved as assets/call-hero.jpg
Then it rewrites the three tiles between their weekly markers in index.html and sets
today's date on the homepage's dateModified and its sitemap lastmod.
The same two counts go into "Inside the library" and "What members get" on the Heartbeat page.

It also writes "This week: {title}" into the Friday call section of every
question page and onto the Friday call page (/friday-call/), from call.title. Run it on Wednesday, when the Friday topic is chosen. The
line stays up after the call, naming the most recent one, until the next topic is set.
Question pages keep their dateModified and sitemap lastmod: a new topic is not a
significant update to the page.
--support PATH    the checked-out support repo; writes the title, larger, above "Get the replay" on
                  support.workingfromtheheart.com. Push that repo too.
--questions-only  leave the homepage and sitemap alone
"""
import argparse, datetime, html, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

TILE = """<div style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:14px">
<a href="{url}" style="display:block"><img loading="lazy" src="{img}" width="1280" height="720" alt="{alt}" style="width:100%;height:auto;aspect-ratio:16 / 9;object-fit:cover;border-radius:32px;display:block;border:1px solid #b0bec5"></a>
<h3 style="margin:6px 0 0;font-size:24px;font-weight:600;line-height:1.3;color:#0f4c5c"><a href="{url}" style="color:inherit;text-decoration:none">{heading}</a></h3>
<p style="margin:10px 0 0;font-size:19px">{label} <em>{title}</em></p>
<p style="margin:10px 0 0;font-size:17px;color:#555;font-style:italic">{excerpt}</p>
<a class="card-link" href="{url}" style="margin-top:auto;padding:8px 0;color:#0f4c5c;font-weight:600">{cta}</a>
</div>"""

HEARTBEAT = """<div style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:14px">
<a href="{url}" style="display:block"><img loading="lazy" src="/assets/heartbeat-door.jpg" width="1440" height="810" alt="An arched door held open, with warm light falling across the floor" style="width:100%;height:auto;aspect-ratio:16 / 9;object-fit:cover;border-radius:32px;display:block;border:1px solid #b0bec5"></a>
<h3 style="margin:6px 0 0;font-size:24px;font-weight:600;line-height:1.3;color:#0f4c5c"><a href="{url}" style="color:inherit;text-decoration:none">Heartbeat Membership</a></h3>
<p style="margin:10px 0 0;font-size:19px"><strong>{calls} support calls</strong> and <strong>{releases} guided releases</strong> so far</p>
<p style="margin:10px 0 0;font-size:17px;color:#555;font-style:italic">It's three in the morning and something's eating at you. Press play and let go with us. Your membership helps keep the Friday call free.</p>
<a class="card-link" href="{url}" style="margin-top:auto;padding:8px 0;color:#0f4c5c;font-weight:600">{cta}</a>
</div>"""


SCHEDULE = '<p style="margin:10px 0 0;font-size:19px">Fridays at 9:00 a.m. Pacific, on Zoom</p>\n'


def with_schedule(tile):
    """Put the weekly call time under the Friday tile's heading."""
    return tile.replace("</h3>\n", "</h3>\n" + SCHEDULE, 1)


def heartbeat_cta(hb):
    """The offer text shows through its last day, then the link goes back to normal."""
    offer = hb.get("offer")
    if offer and datetime.date.today().isoformat() <= offer["through"]:
        return offer["text"]
    return "About Heartbeat"


def smart(markup):
    """Curly quotes and apostrophes in visible text; tags and attributes are left alone."""
    def fix(m):
        s = m.group(1).replace("&quot;", '"')
        s = re.sub(r'(^|[\s(])"', "\\1\u201c", s).replace('"', "\u201d").replace("'", "\u2019")
        return ">" + s + "<"
    return re.sub(r">([^<>]+)<", fix, markup)


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}", f"{d.day} {MONTHS[d.month - 1]}"


def replace_block(text, name, new):
    pat = re.compile(rf"(<!-- weekly:{name}:start -->\n).*?(\n<!-- weekly:{name}:end -->)", re.S)
    if not pat.search(text):
        sys.exit(f"marker weekly:{name} not found in index.html")
    return pat.sub(lambda m: m.group(1) + new + m.group(2), text)


CALL_LINK = '<a class="card-link" href="https://support.workingfromtheheart.com/"'
Q_START, Q_END = "<!-- call-topic:start -->", "<!-- call-topic:end -->"
Q_LINE = '<p style="margin:14px 0 0">This week: <em>{title}</em></p>'

# Larger on the support page, where the title is the focus. Not bold: bold read as a link.
S_LINE = ('<p style="margin:0;font-size:18px;color:#555">This week:</p>'
          '<p style="margin:6px 0 0;font-size:clamp(28px,4vw,36px);line-height:1.2;font-weight:500;'
          'font-style:italic;letter-spacing:-0.01em;color:#0f4c5c;text-wrap:balance">{title}</p>')


def notice_for(call):
    """The notice applies only while call.date is the call it was written after."""
    note = call.get("notice")
    return note if note and note.get("after") == call["date"] else None


def update_questions(call):
    """Write the current call topic into every question page."""
    if not call["title"].strip():
        sys.exit("weekly.json: call.title is blank; nothing changed")
    note = notice_for(call)
    esc = lambda v: html.escape(v, quote=False)
    if note:
        line = f'<p style="margin:14px 0 0">{esc(note["headline"])}. {esc(note["next"])}.</p>'
    else:
        line = Q_LINE.format(title=esc(call["title"]))
    block = Q_START + line + Q_END
    pages = sorted((ROOT / "questions").glob("*/index.html"))
    out = {}
    for page in pages:
        t = page.read_text()
        if t.count(Q_START) == 1 and t.count(Q_END) == 1:
            t = re.sub(re.escape(Q_START) + ".*?" + re.escape(Q_END), lambda m: block, t, flags=re.S)
        elif Q_START not in t and Q_END not in t and t.count(CALL_LINK) == 1:
            t = t.replace(CALL_LINK, block + CALL_LINK)   # a page new since the last run
        else:
            sys.exit(f"{page}: can't find where the call topic goes; no question page changed")
        out[page] = t
    for page, t in out.items():
        page.write_text(t)
    fp = ROOT / "friday-call/index.html"
    ft = fp.read_text()
    if ft.count(Q_START) != 1 or ft.count(Q_END) != 1:
        sys.exit("friday-call/index.html: call-topic markers not found")
    fblock = Q_START + '<p class="call">' + esc(note["next"] if note else call["title"]) + '</p>' + Q_END
    label = esc(note["headline"]) if note else "This week:"
    ft, n = re.subn(r'<p class="label">.*?</p>', lambda m: f'<p class="label">{label}</p>', ft)
    if n != 1:
        sys.exit("friday-call/index.html: call label not found")
    fp.write_text(re.sub(re.escape(Q_START) + ".*?" + re.escape(Q_END), lambda m: smart(fblock), ft, flags=re.S))
    print(f"Question pages: {len(pages)} show '{call['title']}'")


def update_support(call, repo):
    """Write the current call topic into the support landing page (a separate repo)."""
    page = pathlib.Path(repo) / "index.html"
    t = page.read_text()
    if t.count(Q_START) != 1 or t.count(Q_END) != 1:
        sys.exit(f"{page}: call-topic markers not found; support page not changed")
    note = notice_for(call)
    esc = lambda v: html.escape(v, quote=False)
    if note:
        line = S_LINE.replace("This week:", esc(note["headline"])).replace("font-style:italic;", "")
        line = line.format(title=esc(note["next"]))
    else:
        line = S_LINE.format(title=esc(call["title"]))
    block = Q_START + line + Q_END
    page.write_text(re.sub(re.escape(Q_START) + ".*?" + re.escape(Q_END), lambda m: block, t, flags=re.S))
    print(f"Support page shows '{call['title']}'; push the support repo")


def update_heartbeat_page(hb):
    """Write the same counts as the home tile into the Heartbeat page."""
    page = ROOT / "heartbeat/index.html"
    t = page.read_text()
    new = (f"<strong>{int(hb['support_calls'])} support calls</strong> and "
           f"<strong>{int(hb['releases'])} guided releases</strong>")
    t, n = re.subn(r"(<!-- weekly:counts:start -->).*?(<!-- weekly:counts:end -->)",
                   lambda m: m.group(1) + new + m.group(2), t, flags=re.S)
    if n != 1:
        sys.exit("heartbeat/index.html: weekly:counts markers not found; counts not changed")
    for name, value in (("calls", hb["support_calls"]), ("releases", hb["releases"])):
        t, n = re.subn(rf"(<!-- weekly:{name}:start -->).*?(<!-- weekly:{name}:end -->)",
                       lambda m: m.group(1) + str(int(value)) + m.group(2), t, flags=re.S)
        if n != 1:
            sys.exit(f"heartbeat/index.html: weekly:{name} markers not found; counts not changed")
    page.write_text(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release-thumb")
    ap.add_argument("--call-hero")
    ap.add_argument("--support")
    ap.add_argument("--questions-only", action="store_true")
    a = ap.parse_args()
    data = json.loads((ROOT / "tools/weekly.json").read_text())
    update_questions(data["call"])
    if a.support:
        update_support(data["call"], a.support)
    else:
        print("Support page NOT updated: pass --support PATH when the topic changes")
    if a.questions_only:
        return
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
        heading="A live call every Friday", label="This week:",
        title=e(call['title']), excerpt=e(call['excerpt']),
        cta="How the Friday call works")
    note = notice_for(call)
    if note:
        call_html = TILE.format(
            url=e(call["url"]), img=f"/assets/call-notice.jpg?v={datetime.date.today().isoformat()}",
            alt=e(f"{note['headline']}. {note['next']}."),
            heading="A live call every Friday", label=e(note["headline"]), title="",
            excerpt=e(f"{note['next']}. See you then."),
            cta="How the Friday call works").replace(" <em></em>", "")
    if a.release_thumb:
        rel_img = f"/assets/release-thumb.jpg?v={datetime.date.today().isoformat()}"
    elif rel.get("thumb", "").startswith("https://"):
        rel_img = rel["thumb"]
    else:
        rel_img = f"/assets/release-thumb.jpg?v={datetime.date.today().isoformat()}"
    rel_html = TILE.format(
        url=e(rel["url"]), img=e(rel_img),
        alt=e(f"Guided release: {rel['title']}"),
        heading="A recorded release on Tuesdays", label="This week:",
        title=e(rel['title']), excerpt=e(rel['excerpt']),
        cta="Get this week's release")
    hb = data["heartbeat"]
    hb_html = HEARTBEAT.format(
        url=e(hb["url"]), calls=int(hb["support_calls"]), releases=int(hb["releases"]), cta=e(heartbeat_cta(hb)))

    idx = ROOT / "index.html"
    t = idx.read_text()
    t = replace_block(t, "call", smart(with_schedule(call_html)))
    t = replace_block(t, "release", smart(rel_html))
    t = replace_block(t, "heartbeat", smart(hb_html))
    update_heartbeat_page(hb)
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
