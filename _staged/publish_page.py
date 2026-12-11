#!/usr/bin/env python3
"""Apply one staged question page to a checkout of the site repo.
Usage: publish_page.py <slug> <repo_dir> <staged_dir> [YYYY-MM-DD]
Copies the page, adds it to the FAQ list, sitemap, and the related pills of the existing pages named in manifest add_to."""
import sys, json, re, shutil, os, datetime
slug, repo, staged = sys.argv[1:4]
day = sys.argv[4] if len(sys.argv) > 4 else datetime.date.today().isoformat()
m = {p['slug']: p for p in json.load(open(f'{staged}/manifest.json'))}[slug]
url = f'https://workingfromtheheart.com/questions/{slug}/'
# 1. page
os.makedirs(f'{repo}/questions/{slug}', exist_ok=True)
h = open(f'{staged}/questions/{slug}/index.html', encoding='utf-8').read()
h = re.sub(r'"dateModified": "[^"]+"', f'"dateModified": "{day}"', h)
open(f'{repo}/questions/{slug}/index.html', 'w', encoding='utf-8').write(h)
# 2. FAQ list
f = open(f'{repo}/faq/index.html', encoding='utf-8').read()
li = f'<li><a href="/questions/{slug}/">{m["h2"]}</a></li>\n'
assert f'/questions/{slug}/' not in f, 'already in FAQ'
i = f.index('</ul>', f.index('What people ask about'))
f = f[:i] + li + f[i:]
f = re.sub(r'(faq/", "url": "https://workingfromtheheart.com/faq/".{0,400}?"dateModified": ")[^"]+', lambda x: x.group(1) + day, f, count=1, flags=re.S)
open(f'{repo}/faq/index.html', 'w', encoding='utf-8').write(f)
# 3. sitemap
s = open(f'{repo}/sitemap.xml', encoding='utf-8').read()
assert url not in s
entry = f'  <url><loc>{url}</loc><lastmod>{day}</lastmod></url>\n'
s = s.replace('</urlset>', entry + '</urlset>')
open(f'{repo}/sitemap.xml', 'w', encoding='utf-8').write(s)
# 4. related pills on existing pages
pill = '<a class="pill" href="/questions/{s}/" style="background:#fff;color:#0f4c5c;border:1px solid #b0bec5;border-radius:32px;padding:16px 28px;font-size:19px;font-weight:500">{l}</a>'
for t in m['add_to']:
    p = f'{repo}/questions/{t}/index.html'
    x = open(p, encoding='utf-8').read()
    i = x.index('<nav aria-label="Related questions"'); j = x.index('</nav>', i)
    x = x[:j] + pill.format(s=slug, l=m['h2']) + x[j:]
    open(p, 'w', encoding='utf-8').write(x)
# 5. home page pill (only for pages with a home_pill label), placed before the spiraling-thoughts pill
if m.get('home_pill'):
    hp = f'{repo}/index.html'
    hx = open(hp, encoding='utf-8').read()
    anchor = '<a class="pill" href="/questions/spiraling-thoughts/"'
    assert hx.count(anchor) == 1 and f'/questions/{slug}/' not in hx
    hpill = ('<a class="pill" href="/questions/' + slug + '/" style="background:#fff;color:#0f4c5c;border:1px solid #b0bec5;border-radius:32px;padding:16px 28px;font-size:22px;font-weight:500">' + m['home_pill'] + '</a> ')
    open(hp, 'w', encoding='utf-8').write(hx.replace(anchor, hpill + anchor))
print('applied', slug, day)
