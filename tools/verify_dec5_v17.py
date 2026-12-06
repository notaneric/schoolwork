"""Verify the Dec 5 dashboard changes: v17 (the Dec 5 D2L exports: Ch 6 and Ch 7 homework, the Personal
Reflection, both final-exam cards, the oral presentation and quiz cards, six calendar markers) and v18
(the same day's fix: v17 wrote the status 'done', which the page does not have; and the due labels
counted 24-hour blocks, so an exam two calendar days away read "Tomorrow" and a card one minute late
read "1d overdue").

Usage: python tools/verify_dec5_v17.py [page.html]   (default: index.html)
Devices: fresh; a real v16 device (state made by loading the page from before the v17 flag, then
carried into the new page with an init script); a v16 device with hand edits (each edited field must
be kept while the unedited fields beside it still move); a device that ran the shipped v17 page (its
six 'done' cards must become complete); that device with one of the six unchecked by hand (kept);
an upgraded device, the path Eric's own devices took (v16 state, then the shipped v17 page, then this
one), where the fixed status must carry a stamp above v17's; two reloads each (idempotent).

The page's own rules are checked, not only the values this file expects: every stored status must be
one the Status box offers (or 'missed'), each finished card must pass the page's isComplete, and the
Completed tab must list them. v17 shipped with this file asserting status == 'done', the very value
that was wrong, so it passed.

Failing controls (each must FAIL):
  --control       the fresh-device checks against the pre-v17 page from git
  --control-v17   the page-rule and due-label checks against the shipped v17 page from git: it must
                  fail on the status vocabulary, isComplete, the Completed tab and the due labels
  --control-stamp the whole run against this page with MIGRATION_STAMP put back to v17's: it must fail
                  on the six stamp checks and nothing else (an equal stamp loses a sync merge to the
                  stored 'done', and the v18 flag spreads, so the fix would never retry)
  --control-clock the whole run against this page with migrate() saving at clock time instead of at
                  MIGRATION_STAMP: the same six checks and nothing else (a clock-time stamp would also
                  beat a real edit made on another device)
A control that passes, or fails any other way than the one named for it (MUST_FAIL), prints
CONTROL BROKEN and exits 2.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEY = 'boris_school_fall2026'
FLAG = 'fall2026_dec5_v17'
FLAG18 = 'fall2026_dec5_v18'
CONTROL = '--control' in sys.argv
CONTROL17 = '--control-v17' in sys.argv
CONTROLSTAMP = '--control-stamp' in sys.argv
CONTROLCLOCK = '--control-clock' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
# the v16 page = the parent of the first commit that introduced the v17 flag (HEAD while it is unshipped);
# the shipped v17 page = that commit itself
git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout
intro = git('log', '-S', FLAG, '--format=%H', '--', 'index.html').split()
REV = (intro[-1] + '~1') if intro else 'HEAD'
old_html = git('show', f'{REV}:index.html')
assert 'chem1211_nov16_v16' in old_html and FLAG not in old_html, f'{REV} is not the v16 page'
tmp = pathlib.Path(tempfile.mkdtemp())
OLD = tmp / 'index_v16.html'
OLD.write_text(old_html, encoding='utf-8')
V17 = V17_STAMP = None
STAMP_RE = r'const MIGRATION_STAMP = (\d+);'
if intro:
    v17_html = git('show', f'{intro[-1]}:index.html')
    assert FLAG in v17_html and FLAG18 not in v17_html, f'{intro[-1]} is not the shipped v17 page'
    V17 = tmp / 'index_v17.html'
    V17.write_text(v17_html, encoding='utf-8')
    V17_STAMP = int(re.search(STAMP_RE, v17_html).group(1))
PAGE = pathlib.Path(args[0]).resolve() if args else ROOT / 'index.html'
if CONTROLSTAMP or CONTROLCLOCK:
    cur = PAGE.read_text(encoding='utf-8')
    SAVE = 'save(db, MIGRATION_STAMP)'
    assert V17_STAMP is not None and len(re.findall(STAMP_RE, cur)) == 1 and cur.count(SAVE) == 1, \
        'no single MIGRATION_STAMP or migrate() save to change'
    PAGE = tmp / 'index_mutant.html'
    PAGE.write_text(re.sub(STAMP_RE, f'const MIGRATION_STAMP = {V17_STAMP};', cur) if CONTROLSTAMP
                    else cur.replace(SAVE, 'save(db)'), encoding='utf-8')
NEW = OLD if CONTROL else V17 if CONTROL17 else PAGE
PAGE_STAMP = int(re.search(STAMP_RE, NEW.read_text(encoding='utf-8')).group(1))
# What each control must fail on (a substring of the check's message). The two stamp controls must
# fail on the six stamp checks and nothing else.
MUST_FAIL = {'pre-v17': ['present exactly once', 'v17 flag set'],
             'v17': ['every stored status is one the page knows', "by the page's own isComplete",
                     'the Completed tab lists', "reads '2d'", "reads 'Overdue'", 'clocks fall back'],
             'stamp': ['status stamp']}
fails, oks = [], []

NEW_IDS = ['chem1211-knewton-6-1-3', 'chem1211-ps7-ch6', 'chem1211-knewton-7-1-4', 'chem1211-ps8-ch7',
           'sci2900-personal-reflection']
# the six finished cards and the status each must hold
FINISHED = {'chem1211-knewton-6-1-3': 'graded', 'chem1211-ps7-ch6': 'graded', 'chem1211-knewton-7-1-4': 'graded',
            'chem1211-ps8-ch7': 'graded', 'chem1211-inclass-quizzes': 'graded', 'sci2900-oral-presentation': 'submitted'}
TOPIC_DATES = {'chem1211-ch6': '2026-11-02', 'chem1211-ch7': '2026-11-09', 'chem1211-ch10': '2026-10-28',
               'chem1211-ch11': '2026-11-11', 'chem1211-quizzes': '2026-10-26', 'sci2900-pres': '2026-11-02'}
TOPIC_TEXT = {'chem1211-ch6': 'taught through Nov 9', 'chem1211-ch7': 'Nov 9 to the last lecture',
              'chem1211-ch10': 'section 10.1 only', 'chem1211-ch11': 'never taught as a chapter',
              'chem1211-quizzes': 'ten in all', 'sci2900-pres': 'six class days'}
# formatDue with the clock fixed at Sat Dec 5 2026, 2:00 PM Eastern
CLOCK = '2026-12-05T14:00:00-05:00'
DUE_CASES = [('2026-12-07T08:00:00-05:00', '2d', 'Mon 8:00 AM, two calendar days out'),
             ('2026-12-07T10:15:00-05:00', '2d', 'Mon 10:15 AM'),
             ('2026-12-06T23:59:00-05:00', 'Tomorrow', 'Sun 11:59 PM'),
             ('2026-12-06T13:00:00-05:00', '23h 0m left', 'Sun 1:00 PM, under 24 hours'),
             ('2026-12-08T13:00:00-05:00', '3d', 'Tue 1:00 PM'),
             ('2026-12-11T23:59:00-05:00', '6d', 'Fri 11:59 PM'),
             ('2026-12-12T13:00:00-05:00', 'Dec 12', 'a week out'),
             ('2026-12-04T23:59:00-05:00', '1d overdue', 'last night'),
             ('2026-12-04T08:00:00-05:00', '1d overdue', 'yesterday 8:00 AM, 30 hours ago'),
             ('2026-12-03T23:59:00-05:00', '2d overdue', 'Thursday night'),
             ('2026-12-05T13:59:00-05:00', 'Overdue', 'a minute ago'),
             ('2026-12-05T00:01:00-05:00', 'Overdue', 'just after midnight today'),
             ('2026-12-05T14:30:00-05:00', '30m left', 'half an hour')]
# The day clocks fall back is 25 hours long: at 12:10 AM, 11:59 PM that night is 24 h 49 min away and
# still today's date. (clock, due, label)
FALLBACK = ('2026-11-01T00:10:00-04:00', '2026-11-01T23:59:00-05:00', '24h 49m left')


def ok(c, m):
    (oks if c else fails).append(m)


def get(db, coll, id_):
    xs = [x for x in ((db or {}).get(coll) or []) if x.get('id') == id_]
    return xs[0] if len(xs) == 1 else {'_count': len(xs)}


def state(pg):
    return pg.evaluate("k => JSON.parse(localStorage.getItem(k) || 'null')", KEY)


def open_page(b, path, st=None, clock=None):
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, timezone_id='America/New_York')
    if st is not None:
        ctx.add_init_script(f"if (!sessionStorage.getItem('seeded')) {{ localStorage.setItem({KEY!r}, {st!r}); sessionStorage.setItem('seeded', '1'); }}")
    pg = ctx.new_page()
    if clock:
        pg.clock.set_fixed_time(clock)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'supabase' not in m.text.lower() else None)
    pg.goto(path.as_uri())
    pg.wait_for_timeout(600)
    return ctx, pg, errs


def check_v17(db, who, skip=()):
    """Everything v17 and v18 should leave on a device that never touched these fields. `skip` names
    the (id, field) pairs a hand-edit test owns, which are checked separately."""
    for i in NEW_IDS:
        ok(get(db, 'assignments', i).get('id') == i, f'{who}: {i} present exactly once')
    ok(get(db, 'assignments', 'sci2900-personal-reflection').get('status') == 'todo', f'{who}: the reflection arrives todo')
    for i, want in FINISHED.items():
        if (i, 'status') not in skip:
            got = get(db, 'assignments', i).get('status')
            ok(got == want, f'{who}: {i} status = {want} (got {got!r})')
    q = get(db, 'assignments', 'chem1211-inclass-quizzes')
    ok(q.get('dueDate') == '2026-11-16T10:00:00-05:00', f'{who}: quiz card dated Nov 16 (got {q.get("dueDate")!r})')
    if ('quiz', 'notes') not in skip:
        ok((q.get('notes') or '').startswith('Over: In-Class Quiz 10 on Nov 16 was the last'), f'{who}: quiz card says the quizzes are over')
        ok('the date on this card' not in (q.get('notes') or ''), f'{who}: quiz card no longer calls Nov 30 its date')
    ok('Oct 26 to Nov 16' in (q.get('title') or ''), f'{who}: quiz card title ends at Nov 16')
    t = get(db, 'assignments', 'sci2900-oral-presentation')
    if ('talk', 'dueDate') not in skip:
        ok(t.get('dueDate') == '2026-11-16T09:00:00-05:00', f'{who}: oral presentation moved to Nov 16 (got {t.get("dueDate")!r})')
    ok((t.get('notes') or '').startswith('You presented Mon Nov 16'), f'{who}: oral presentation notes rewritten')
    cf = get(db, 'assignments', 'chem1211-final')
    if ('chemfinal', 'notes') not in skip:
        ok((cf.get('notes') or '').startswith('Confirmed by the final study guide'), f'{who}: CHEM final carries the study-guide details')
    ok(cf.get('dueDate') == '2026-12-07T10:15:00-05:00', f'{who}: CHEM final still Mon Dec 7, 10:15')
    sf = get(db, 'assignments', 'sci2900-final')
    ok((sf.get('notes') or '').startswith('The CSU exam matrix gives this course'), f'{who}: SCI final says to ask whether it meets')
    for tid, d in TOPIC_DATES.items():
        tp = get(db, 'topics', tid)
        if (tid, 'startsDate') not in skip:
            ok(tp.get('startsDate') == d, f'{who}: {tid} starts {d} (got {tp.get("startsDate")!r})')
        if (tid, 'title') not in skip:
            ok(TOPIC_TEXT[tid] in (tp.get('title') or ''), f'{who}: {tid} title rewritten')
    meta = (db or {}).get('meta') or {}
    ok(meta.get(FLAG) is True, f'{who}: v17 flag set')
    ok(meta.get(FLAG18) is True, f'{who}: v18 flag set')


def check_rules(pg, who, finished):
    """The page's own rules, read from the page: the Status box's values, isComplete, the Completed tab."""
    db = state(pg)
    vocab = set(pg.evaluate("() => [...document.querySelectorAll('#f-status option')].map(o => o.value)")) | {'missed'}
    ok(len(vocab) >= 4, f'{who}: the Status box lists its values ({sorted(vocab)})')
    odd = sorted({f"{a.get('id')}={a.get('status')!r}" for a in db.get('assignments', []) if a.get('status') not in vocab})
    ok(not odd, f'{who}: every stored status is one the page knows (not: {odd[:6]})')
    for i in finished:
        st = get(db, 'assignments', i).get('status')
        ok(pg.evaluate("s => isComplete({status: s})", st) is True, f'{who}: {i} counts as complete by the page\'s own isComplete (status {st!r})')
    pg.evaluate("setView('list')")
    pg.click("button.tab[onclick*=\"'done'\"]")  # a real click: setListTab reads the click event
    pg.wait_for_timeout(250)
    rows = pg.locator('.assignment-row').count()
    ok(rows == len(finished), f'{who}: the Completed tab lists {len(finished)} cards (got {rows})')
    pg.click("button.tab[onclick*=\"'upcoming'\"]")
    pg.wait_for_timeout(250)
    up = pg.locator('.assignment-row').all_inner_texts()
    ok(not any('Problem Set 8 (Chapter 7)' in r for r in up) or 'chem1211-ps8-ch7' not in finished,
       f'{who}: a finished card is not in the Upcoming tab')


def check_due(b, who):
    ctx, pg, errs = open_page(b, NEW, clock=CLOCK)
    for iso, want, what in DUE_CASES:
        got = pg.evaluate("s => formatDue(new Date(s))", iso)
        ok(got == want, f'{who}: on Sat Dec 5 at 2 PM, {what} reads {want!r} (got {got!r})')
    pg.evaluate("setView('list')")
    pg.click("button.tab[onclick*=\"'upcoming'\"]")
    pg.wait_for_timeout(250)
    row = [r for r in pg.locator('.assignment-row').all_inner_texts() if 'CHEM 1211 Final Exam' in r]
    ok(len(row) == 1 and 'Tomorrow' not in row[0] and '2d' in row[0], f'{who}: the CHEM final row reads 2d, not Tomorrow ({row[:1]})')
    ok(not errs, f'{who}: no page errors with the clock fixed {errs[:2]}')
    ctx.close()
    clock, iso, want = FALLBACK
    ctx, pg, errs = open_page(b, NEW, clock=clock)
    got = pg.evaluate("s => formatDue(new Date(s))", iso)
    ok(got == want, f'{who}: at 12:10 AM on the day clocks fall back, 11:59 PM that night reads {want!r} (got {got!r})')
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    if CONTROL17:
        ctx, pg, errs = open_page(b, NEW)
        check_rules(pg, 'v17 page', list(FINISHED))
        ctx.close()
        check_due(b, 'v17 page')
    else:
        # fresh device
        ctx, pg, errs = open_page(b, NEW)
        check_v17(state(pg), 'fresh')
        pg.evaluate("setView('resources')")
        pg.wait_for_timeout(300)
        body = pg.inner_text('body')
        # group labels render in uppercase (CSS text-transform), and innerText returns them that way
        ok('final exam: mon dec 7, 10:15 am to 12:15 pm, ldsc 210' in body.lower(), 'fresh: Resources opens with the final-exam group')
        ok('Final study guide: scope, six focus areas' in body, 'fresh: the final study guide is listed')
        ok('Thirty-eight levels' in body and 'Thirty-seven levels' not in body, 'fresh: the game card says 38 levels')
        html = pg.content()
        ok('Exam 3 (Nov 18): graded and returned Nov 20' in html, 'fresh: Exam 3 group present')
        ok('38 Chem 1211 Lecture Slides - Nov 30.pdf' in html.replace('%20', ' '), 'fresh: the Nov 30 deck is linked')
        ok(not errs, f'fresh: no page errors {errs[:2]}')
        if not CONTROL:
            check_rules(pg, 'fresh', list(FINISHED))
        ctx.close()
    if not CONTROL and not CONTROL17:
        check_due(b, 'fresh')
        # a real v16 device, then the new page
        c0, p0, _ = open_page(b, OLD)
        v16 = p0.evaluate('k => localStorage.getItem(k)', KEY)
        c0.close()
        ok(v16 and FLAG not in v16 and 'chem1211_nov16_v16' in v16, 'v16 device state built from the pre-v17 page')
        ctx, pg, errs = open_page(b, NEW, v16)
        db = state(pg)
        check_v17(db, 'v16 device')
        snap = json.dumps([db.get('assignments'), db.get('topics')], sort_keys=True)
        for i in range(2):
            pg.reload()
            pg.wait_for_timeout(400)
            d2 = state(pg)
            ok(json.dumps([d2.get('assignments'), d2.get('topics')], sort_keys=True) == snap, f'v16 device: nothing changes on reload {i + 1}')
        check_rules(pg, 'v16 device', list(FINISHED))
        ok(not errs, f'v16 device: no page errors {errs[:2]}')
        ctx.close()
        # hand edits survive; the unedited fields beside them still move
        d = json.loads(v16)
        for a in d['assignments']:
            if a['id'] == 'chem1211-inclass-quizzes':
                a['notes'] = 'My own quiz note.'
            if a['id'] == 'sci2900-oral-presentation':
                a['dueDate'] = '2026-11-18T09:00:00-05:00'
            if a['id'] == 'chem1211-final':
                a['notes'] = 'My own final note.'
        for tp in d['topics']:
            if tp['id'] == 'chem1211-ch6':
                tp['title'] = 'My own Ch 6 title.'
            if tp['id'] == 'chem1211-ch7':
                tp['startsDate'] = '2026-11-10'
        ctx, pg, errs = open_page(b, NEW, json.dumps(d))
        db = state(pg)
        check_v17(db, 'edited device', skip={('quiz', 'notes'), ('talk', 'dueDate'), ('chemfinal', 'notes'),
                                             ('chem1211-ch6', 'title'), ('chem1211-ch7', 'startsDate')})
        ok(get(db, 'assignments', 'chem1211-inclass-quizzes').get('notes') == 'My own quiz note.', 'edited device: quiz note kept')
        ok(get(db, 'assignments', 'sci2900-oral-presentation').get('dueDate') == '2026-11-18T09:00:00-05:00', 'edited device: presentation date kept')
        ok(get(db, 'assignments', 'chem1211-final').get('notes') == 'My own final note.', 'edited device: final note kept')
        ok(get(db, 'topics', 'chem1211-ch6').get('title') == 'My own Ch 6 title.', 'edited device: Ch 6 title kept')
        ok(get(db, 'topics', 'chem1211-ch7').get('startsDate') == '2026-11-10', 'edited device: Ch 7 date kept')
        ok(not errs, f'edited device: no page errors {errs[:2]}')
        ctx.close()
        # a device that ran the shipped v17 page holds 'done' on six cards; v18 must make them complete
        if V17 is not None and V17.read_text(encoding='utf-8') != NEW.read_text(encoding='utf-8'):
            c0, p0, _ = open_page(b, V17)
            v17 = p0.evaluate('k => localStorage.getItem(k)', KEY)
            c0.close()
            had = [a['id'] for a in json.loads(v17)['assignments'] if a.get('status') == 'done']
            ok(sorted(had) == sorted(FINISHED), f'v17 device state built from the shipped v17 page: six cards hold done ({len(had)})')
            ctx, pg, errs = open_page(b, NEW, v17)
            db = state(pg)
            check_v17(db, 'v17 device')
            snap = json.dumps([db.get('assignments'), db.get('topics')], sort_keys=True)
            for i in range(2):
                pg.reload()
                pg.wait_for_timeout(400)
                d2 = state(pg)
                ok(json.dumps([d2.get('assignments'), d2.get('topics')], sort_keys=True) == snap, f'v17 device: nothing changes on reload {i + 1}')
            check_rules(pg, 'v17 device', list(FINISHED))
            ok(not errs, f'v17 device: no page errors {errs[:2]}')
            ctx.close()
            # ... and a card Eric unchecked by hand on that device stays unchecked
            d = json.loads(v17)
            for a in d['assignments']:
                if a['id'] == 'chem1211-ps7-ch6':
                    a['status'] = 'todo'
            ctx, pg, errs = open_page(b, NEW, json.dumps(d))
            db = state(pg)
            check_v17(db, 'v17 device, one unchecked', skip={('chem1211-ps7-ch6', 'status')})
            ok(get(db, 'assignments', 'chem1211-ps7-ch6').get('status') == 'todo', 'v17 device, one unchecked: the unchecked card stays todo')
            check_rules(pg, 'v17 device, one unchecked', [i for i in FINISHED if i != 'chem1211-ps7-ch6'])
            ctx.close()
            # the path Eric's own devices took: v16 state, then the shipped v17 page, then this one. v17
            # stamped its status write, and the fix must carry a higher stamp: in the sync merge an equal
            # stamp keeps the stored 'done', and the v18 flag spreads, so the fix would never retry.
            c0, p0, _ = open_page(b, V17, v16)
            up = p0.evaluate('k => localStorage.getItem(k)', KEY)
            c0.close()
            was = {a['id']: ((a.get('_ts') or {}).get('status'), a.get('status')) for a in json.loads(up)['assignments']}
            ok(all(was.get(i) == (V17_STAMP, 'done') for i in FINISHED),
               f"upgraded device built: v17 stamped 'done' at {V17_STAMP} on the six cards ({[was.get(i) for i in FINISHED][:2]})")
            ctx, pg, errs = open_page(b, NEW, up)
            db = state(pg)
            check_v17(db, 'upgraded device')
            for i in FINISHED:
                ts = (get(db, 'assignments', i).get('_ts') or {}).get('status')
                ok(ts == PAGE_STAMP and PAGE_STAMP > V17_STAMP,
                   f"upgraded device: {i} status stamp {ts!r} is the page's migration stamp ({PAGE_STAMP}) and outranks v17's ({V17_STAMP})")
            check_rules(pg, 'upgraded device', list(FINISHED))
            ok(not errs, f'upgraded device: no page errors {errs[:2]}')
            ctx.close()
    b.close()

for f in fails:
    print('FAIL', f)
which = 'pre-v17' if CONTROL else 'v17' if CONTROL17 else 'stamp' if (CONTROLSTAMP or CONTROLCLOCK) else None
if which:
    unfailed = [m for m in MUST_FAIL[which] if not any(m in f for f in fails)]
    stray = [f for f in fails if 'status stamp' not in f] if which == 'stamp' else []
    if unfailed or stray or (which == 'stamp' and len(fails) != len(FINISHED)):
        print(f'CONTROL BROKEN ({len(oks)} ok, {len(fails)} failed): it must fail on {MUST_FAIL[which]}'
              + (' and nothing else' if which == 'stamp' else '') + f'; not failed: {unfailed}; stray: {stray[:3]}')
        sys.exit(2)
print(('CONTROL ' if which else '') + ('PASS' if not fails else 'FAIL') + f' ({len(oks)} ok, {len(fails)} failed)')
sys.exit(1 if fails else 0)
