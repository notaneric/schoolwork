"""An untouched device of any age must end in the same state as a fresh one.

Usage: python tools/verify_old_devices.py [--every N] [--control]
For each sampled version of index.html in git history that differs from the current page: load it
on a fresh device, take the localStorage it leaves, carry that into the current page, and compare
every card and calendar marker with what a fresh device gets from the current page. A missing item,
an extra item, a duplicate id, a differing field or a page error fails.

Why: the per-version harnesses (verify_dec5_v17.py and the ones before it) build their old device
from the single version before the change, so a phone that last opened the page several versions
ago is never tested by them. Added 2026-12-05 with v17, when this sweep was first run by hand.

Failing control: --control runs the same sweep against a copy of the current page whose newest
migration block is switched off (`if (!db.meta.<flag>) {` becomes `if (false) {`), and must FAIL on
the fields that block moves. The newest flag is the last `db.meta.<name> = true;` in the page.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
ROOT = pathlib.Path(__file__).resolve().parents[1]
KEY = 'boris_school_fall2026'
CONTROL = '--control' in sys.argv
EVERY = int(sys.argv[sys.argv.index('--every') + 1]) if '--every' in sys.argv else 5
tmp = pathlib.Path(tempfile.mkdtemp())


def git(*a):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout


cur = (ROOT / 'index.html').read_text(encoding='utf-8').replace('\r\n', '\n')
NEW = ROOT / 'index.html'
if CONTROL:
    newest = re.findall(r'db\.meta\.(\w+) = true;', cur)[-1]
    guard = f'if (!db.meta.{newest}) {{'
    assert cur.count(guard) == 1, f'{guard!r} found {cur.count(guard)} times'
    NEW = tmp / 'control.html'
    NEW.write_text(cur.replace(guard, 'if (false) {'), encoding='utf-8')
    print(f'control: the {newest} block is switched off')


def run(b, path, state=None):
    ctx = b.new_context()
    if state is not None:
        ctx.add_init_script("if (!sessionStorage.getItem('seeded')) { localStorage.setItem(%s, %s); sessionStorage.setItem('seeded', '1'); }"
                            % (json.dumps(KEY), json.dumps(state)))
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:120]))
    pg.goto(path.as_uri())
    pg.wait_for_timeout(700)
    raw = pg.evaluate('k => localStorage.getItem(k)', KEY)
    ctx.close()
    return raw, errs


def index(db, coll):
    out, dup = {}, []
    for x in (db.get(coll) or []):
        if x.get('id') in out:
            dup.append(f'duplicate {x.get("id")}')
        out[x.get('id')] = x
    return out, dup


log = [l.split(' ', 1) for l in git('log', '--format=%H %ad', '--date=short', '--', 'index.html').strip().splitlines()]
old = []
for h, d in log:
    html = git('show', f'{h}:index.html').replace('\r\n', '\n')
    if html and html != cur:
        old.append((h, d, html))
pick = sorted(set([0, 1, 2] + list(range(3, len(old), EVERY)) + [len(old) - 1])) if old else []
pick = [i for i in pick if i < len(old)]
print(f'{len(log)} versions of index.html in history, {len(pick)} older ones sampled')
good = bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    fresh_raw, fresh_errs = run(b, NEW)
    fresh = json.loads(fresh_raw)
    assert not fresh_errs, f'the fresh device has page errors: {fresh_errs[:2]}'
    for i in pick:
        h, d, html = old[i]
        f = tmp / f'{h[:10]}.html'
        f.write_text(html, encoding='utf-8')
        old_raw, _ = run(b, f)
        if not old_raw:
            print(d, h[:7], 'SKIP  that version left no state under this key')
            continue
        new_raw, errs = run(b, NEW, old_raw)
        db = json.loads(new_raw)
        diffs = list(errs)
        for coll in ('assignments', 'topics'):
            fi, _ = index(fresh, coll)
            di, dup = index(db, coll)
            diffs += dup
            diffs += [f'missing {x}' for x in fi if x not in di]
            diffs += [f'extra {x}' for x in di if x not in fi]
            diffs += [f'{x}.{k}' for x in fi if x in di for k, v in fi[x].items()
                      if not k.startswith('_') and di[x].get(k) != v]
        if diffs:
            bad += 1
            print(d, h[:7], f'FAIL  {len(diffs)} differences:', ', '.join(diffs[:6]) + (' ...' if len(diffs) > 6 else ''))
        else:
            good += 1
            print(d, h[:7], 'ok    same cards and markers as a fresh device')
    b.close()

print(('CONTROL ' if CONTROL else '') + ('PASS' if not bad else 'FAIL') + f' ({good} of {good + bad} older devices reach the fresh state)')
sys.exit(1 if bad else 0)
