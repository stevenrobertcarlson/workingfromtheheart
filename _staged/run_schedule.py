#!/usr/bin/env python3
"""Publish every scheduled page whose date has arrived. Run from the main checkout.
Usage: run_schedule.py <staged_dir>   (staged_dir = the _staged folder from the staging branch)
Skips a page that is already live, whose paired video is not yet public (video_date), or whose release thumbnail is missing from assets/.
'date' = earliest page go-live; 'video_date' = day the paired YouTube video is public. Both must have arrived."""
import json, os, subprocess, sys, datetime, zoneinfo
staged = sys.argv[1]
today = datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles')).date().isoformat()
sched = json.load(open(f'{staged}/schedule.json'))
man = {p['slug']: p for p in json.load(open(f'{staged}/manifest.json'))}
done = []
for item in sorted(sched, key=lambda x: x['date']):
    slug = item['slug']
    if item['date'] > today: continue
    if item.get('video_date', '0000') > today:
        print(f"HOLD {slug}: video public {item['video_date']}"); continue
    if os.path.exists(f'questions/{slug}/index.html'): continue
    if man[slug]['release'] and not os.path.exists(f'assets/release-{slug}.jpg'):
        print(f'SKIP {slug}: assets/release-{slug}.jpg missing'); continue
    subprocess.run([sys.executable, f'{staged}/publish_page.py', slug, '.', staged, today], check=True)
    done.append(slug)
open(os.environ.get('GITHUB_OUTPUT', '/dev/null'), 'a').write('published=' + ','.join(done) + '\n')
print('published:', done or 'none')
