"""The published dashboard as a fresh device draws it, judged by the page's own rules.

Usage: python tools/check_live_views.py [url or page.html] [--shots DIR]
       python tools/check_live_views.py --control | --control-active | --control-tile
Default target: the live page, https://notaneric.github.io/schoolwork/index.html
Run it after every deploy, once the live bytes match HEAD. A byte match says the right file is up;
it says nothing about what the file draws. v17 (2026-12-05) was reported live on a byte match while
it drew six finished cards as overdue and labelled both finals "Tomorrow" two calendar days out.

Checks, none of which restates a value a patch writes:
  1. no page errors, and the page's MIGRATION_STAMP is the one in the local index.html
  2. every stored status is one the Status box offers, or 'missed'
  3. the Completed tab draws exactly the cards the page's isComplete accepts, and at least one
  4. no card isComplete accepts is drawn as overdue on the dashboard or listed under Upcoming
  5. the Overdue tile equals the number of overdue rows the dashboard draws
  6. every due label that is overdue or a day or more away matches the calendar-day rule, worked out
     here in Python from the card's own date; a label under 24 hours away is checked for shape only

Failing controls. Each must fail on the checks named and on no others; anything else prints
CONTROL BROKEN and exits 2.
  --control         the shipped v17 page from git: checks 1, 2, 3 and 6 (check 4 passes there for an
                    empty reason, since that page counted no card as finished)
  --control-active  this page with finished cards counted as active: check 4
  --control-tile    this page with the Overdue tile off by one: check 5
"""
import datetime
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import zoneinfo

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE = 'https://notaneric.github.io/schoolwork/index.html'
NY = zoneinfo.ZoneInfo('America/New_York')
STAMP_RE = r'const MIGRATION_STAMP = (\d+);'
CONTROLS = {'--control': '1236', '--control-active': '4', '--control-tile': '5'}   # the checks each must fail
MUTANTS = {'--control-active': ('function isActive(a)   { return !isComplete(a) && !isMissed(a); }',
                                'function isActive(a)   { return !isMissed(a); }'),
           '--control-tile': ("""'success'}">${overdue.length}</div>""", """'success'}">${overdue.length + 1}</div>""")}
ctl = next((c for c in CONTROLS if c in sys.argv), None)
SHOTS = pathlib.Path(sys.argv[sys.argv.index('--shots') + 1]) if '--shots' in sys.argv else None
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] != '--shots']
local = (ROOT / 'index.html').read_text(encoding='utf-8')
local_stamp = int(re.search(STAMP_RE, local).group(1))
tmp = pathlib.Path(tempfile.mkdtemp())

if ctl == '--control':
    git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout
    first = git('log', '-S', 'fall2026_dec5_v17', '--format=%H', '--', 'index.html').split()[-1]
    (tmp / 'index_v17.html').write_text(git('show', f'{first}:index.html'), encoding='utf-8')
    target = (tmp / 'index_v17.html').as_uri()
    print(f'control: the shipped v17 page ({first[:7]})')
elif ctl:
    old, new = MUTANTS[ctl]
    assert local.count(old) == 1, f'{ctl}: expected one {old[:50]!r}, found {local.count(old)}'
    (tmp / 'index_mutant.html').write_text(local.replace(old, new), encoding='utf-8')
    target = (tmp / 'index_mutant.html').as_uri()
    print(f'control: this page with {old[:44]!r} changed')
elif args and not args[0].startswith('http'):
    target = pathlib.Path(args[0]).resolve().as_uri()
else:
    target = (args[0] if args else LIVE) + f'?v={random.randrange(10**9)}'
fails, oks = [], []


def ok(c, m):
    (oks if c else fails).append(m)


def rows(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('.assignment-row')].map(r => ({
        id: ((r.getAttribute('onclick') || '').match(/openEditModal\\('([^']+)'\\)/) || [])[1] || null,
        overdue: r.classList.contains('overdue'),
        label: ((r.querySelector('.due-date') || {}).innerText || '').trim()}))""")


def want_label(due, now):
    """The calendar-day rule. None where the page shows hours and minutes."""
    secs = (due - now).total_seconds()
    cal = (due.date() - now.date()).days
    if secs < 0:
        return f'{-cal}d overdue' if cal < 0 else 'Overdue'
    if secs < 86400 or cal == 0:
        return None
    return 'Tomorrow' if cal == 1 else f'{cal}d' if cal < 7 else f'{due:%b} {due.day}'


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, timezone_id='America/New_York')
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    pg.goto(target)
    pg.wait_for_timeout(1500)
    stamp = pg.evaluate("() => MIGRATION_STAMP")
    ok(stamp == local_stamp, f'1 the page is the version on disk (MIGRATION_STAMP {stamp}, local {local_stamp})')
    cards = pg.evaluate("""() => db.assignments.map(a => ({id: a.id, status: a.status, dueDate: a.dueDate || null,
                           complete: isComplete(a)}))""")
    by_id = {c['id']: c for c in cards}
    complete = {c['id'] for c in cards if c['complete']}
    vocab = set(pg.evaluate("() => [...document.querySelectorAll('#f-status option')].map(o => o.value)")) | {'missed'}
    odd = sorted(f"{c['id']}={c['status']!r}" for c in cards if c['status'] not in vocab)
    ok(len(vocab) >= 4 and not odd, f'2 every stored status is one the page knows {sorted(vocab)} (not: {odd[:6]})')

    pg.evaluate("setView('dashboard')")
    pg.wait_for_timeout(400)
    now = datetime.datetime.fromtimestamp(pg.evaluate("() => Date.now()") / 1000, NY)
    dash = rows(pg)
    tile = pg.evaluate("""() => { const c = [...document.querySelectorAll('.stat-card')].find(x => /overdue/i.test(x.innerText));
                                  return c ? c.querySelector('.stat-value').innerText.trim() : null; }""")
    drawn_over = [r['id'] for r in dash if r['overdue']]
    ok(tile is not None and tile == str(len(drawn_over)), f'5 the Overdue tile ({tile}) equals the overdue rows drawn ({len(drawn_over)})')
    bad = sorted(set(drawn_over) & complete)
    ok(not bad, f'4 no finished card is drawn as overdue on the dashboard (drawn: {bad[:6]})')
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(SHOTS / 'dashboard.png'))

    pg.evaluate("setView('list')")
    pg.click("button.tab[onclick*=\"'done'\"]")  # a real click: setListTab reads the click event
    pg.wait_for_timeout(350)
    got = sorted(r['id'] for r in rows(pg))
    ok(len(complete) > 0 and got == sorted(complete),
       f'3 the Completed tab draws the {len(complete)} cards isComplete accepts (drew {len(got)}; '
       f'missing {sorted(complete - set(got))[:4]}, extra {sorted(set(got) - complete)[:4]})')
    if SHOTS:
        pg.screenshot(path=str(SHOTS / 'completed.png'))

    pg.click("button.tab[onclick*=\"'upcoming'\"]")
    pg.wait_for_timeout(350)
    up = rows(pg)
    bad = sorted({r['id'] for r in up} & complete)
    ok(not bad, f'4 no finished card is listed under Upcoming (listed: {bad[:6]})')
    wrong, shape, checked = [], [], 0
    for r in up + dash:
        c = by_id.get(r['id'])
        if not c or not c['dueDate'] or not r['label']:
            continue
        due = datetime.datetime.fromisoformat(c['dueDate'].replace('Z', '+00:00'))
        if due.tzinfo is None:
            due = due.replace(tzinfo=NY)
        want = want_label(due.astimezone(NY), now)
        checked += 1
        if want is None:
            if not re.fullmatch(r'\d+h \d+m left|\d+m left|Due now', r['label']):
                shape.append(f"{r['id']}: {r['label']!r}")
        elif r['label'] != want:
            wrong.append(f"{r['id']}: {r['label']!r}, the calendar says {want!r}")
    ok(checked > 0 and not wrong, f'6 {checked} due labels follow the calendar-day rule (not: {wrong[:4]})')
    ok(not shape, f'6 labels under 24 hours away read as hours and minutes (not: {shape[:4]})')
    ok(not errs, f'1 no page errors {errs[:2]}')
    ctx.close()
    b.close()

for f in fails:
    print('FAIL', f)
if ctl:
    failed = ''.join(sorted({f.split()[0] for f in fails}))
    if failed != CONTROLS[ctl]:
        print(f'CONTROL BROKEN: {ctl} must fail checks {" ".join(CONTROLS[ctl])} and no others; it failed {" ".join(failed) or "none"}')
        sys.exit(2)
print(('CONTROL ' if ctl else '') + ('PASS' if not fails else 'FAIL')
      + f' ({len(oks)} ok, {len(fails)} failed) at {now:%a %b %d %H:%M} Eastern on {target[:70]}')
sys.exit(1 if fails else 0)
