"""Verify the v17 dashboard change: the Dec 5 D2L exports (Ch 6 and Ch 7 homework, the Personal
Reflection, both final-exam cards, the oral presentation and quiz cards, six calendar markers).

Usage: python tools/verify_dec5_v17.py [page.html]   (default: index.html)
Devices: fresh; a real v16 device (state made by loading the page from before the v17 flag, then
carried into the new page with an init script); a v16 device with hand edits (each edited field must
be kept while the unedited fields beside it still move); two reloads (idempotent). Failing control:
`--control` runs the fresh-device checks against the pre-v17 page from git, and they must FAIL.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEY = 'boris_school_fall2026'
FLAG = 'fall2026_dec5_v17'
CONTROL = '--control' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
# the v16 page = the parent of the first commit that introduced the v17 flag (HEAD while it is unshipped)
git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout
intro = git('log', '-S', FLAG, '--format=%H', '--', 'index.html').split()
REV = (intro[-1] + '~1') if intro else 'HEAD'
old_html = git('show', f'{REV}:index.html')
assert 'chem1211_nov16_v16' in old_html and FLAG not in old_html, f'{REV} is not the v16 page'
tmp = pathlib.Path(tempfile.mkdtemp())
OLD = tmp / 'index_v16.html'
OLD.write_text(old_html, encoding='utf-8')
NEW = OLD if CONTROL else (pathlib.Path(args[0]).resolve() if args else ROOT / 'index.html')
fails, oks = [], []

NEW_IDS = ['chem1211-knewton-6-1-3', 'chem1211-ps7-ch6', 'chem1211-knewton-7-1-4', 'chem1211-ps8-ch7',
           'sci2900-personal-reflection']
TOPIC_DATES = {'chem1211-ch6': '2026-11-02', 'chem1211-ch7': '2026-11-09', 'chem1211-ch10': '2026-10-28',
               'chem1211-ch11': '2026-11-11', 'chem1211-quizzes': '2026-10-26', 'sci2900-pres': '2026-11-02'}
TOPIC_TEXT = {'chem1211-ch6': 'taught through Nov 9', 'chem1211-ch7': 'Nov 9 to the last lecture',
              'chem1211-ch10': 'section 10.1 only', 'chem1211-ch11': 'never taught as a chapter',
              'chem1211-quizzes': 'ten in all', 'sci2900-pres': 'six class days'}


def ok(c, m):
    (oks if c else fails).append(m)


def get(db, coll, id_):
    xs = [x for x in ((db or {}).get(coll) or []) if x.get('id') == id_]
    return xs[0] if len(xs) == 1 else {'_count': len(xs)}


def state(pg):
    return pg.evaluate("k => JSON.parse(localStorage.getItem(k) || 'null')", KEY)


def open_page(b, path, st=None):
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    if st is not None:
        ctx.add_init_script(f"if (!sessionStorage.getItem('seeded')) {{ localStorage.setItem({KEY!r}, {st!r}); sessionStorage.setItem('seeded', '1'); }}")
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'supabase' not in m.text.lower() else None)
    pg.goto(path.as_uri())
    pg.wait_for_timeout(600)
    return ctx, pg, errs


def check_v17(db, who, skip=()):
    """Everything v17 should leave on a device that never touched these fields. `skip` names the
    (id, field) pairs a hand-edit test owns, which are checked separately."""
    for i in NEW_IDS:
        ok(get(db, 'assignments', i).get('id') == i, f'{who}: {i} present exactly once')
    st = {i: get(db, 'assignments', i).get('status') for i in NEW_IDS}
    ok(all(st[i] == 'done' for i in NEW_IDS[:4]) and st[NEW_IDS[4]] == 'todo', f'{who}: homework arrives done, the reflection todo')
    q = get(db, 'assignments', 'chem1211-inclass-quizzes')
    want = {'dueDate': '2026-11-16T10:00:00-05:00', 'status': 'done'}
    for k, v in want.items():
        if ('quiz', k) not in skip:
            ok(q.get(k) == v, f'{who}: quiz card {k} = {v} (got {q.get(k)!r})')
    if ('quiz', 'notes') not in skip:
        ok((q.get('notes') or '').startswith('Over: In-Class Quiz 10 on Nov 16 was the last'), f'{who}: quiz card says the quizzes are over')
        ok('the date on this card' not in (q.get('notes') or ''), f'{who}: quiz card no longer calls Nov 30 its date')
    ok('Oct 26 to Nov 16' in (q.get('title') or ''), f'{who}: quiz card title ends at Nov 16')
    t = get(db, 'assignments', 'sci2900-oral-presentation')
    if ('talk', 'dueDate') not in skip:
        ok(t.get('dueDate') == '2026-11-16T09:00:00-05:00', f'{who}: oral presentation moved to Nov 16 (got {t.get("dueDate")!r})')
    ok(t.get('status') == 'done', f'{who}: oral presentation done')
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
    ok(((db or {}).get('meta') or {}).get(FLAG) is True, f'{who}: v17 flag set')


with sync_playwright() as p:
    b = p.chromium.launch()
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
    ctx.close()
    if not CONTROL:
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
    b.close()

for f in fails:
    print('FAIL', f)
print(('CONTROL ' if CONTROL else '') + ('PASS' if not fails else 'FAIL') + f' ({len(oks)} ok, {len(fails)} failed)')
sys.exit(1 if fails else 0)
