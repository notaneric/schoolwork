"""Verify the Spring 2027 rollover in a real browser (python playwright, one context per device state).

  python tools/verify_spring2027.py                 # the working-tree pages, served over local http
  python tools/verify_spring2027.py --live          # the published pages on GitHub Pages
  python tools/verify_spring2027.py --control       # runs the checks on the Fall page as index.html: must FAIL

Devices: [1] fresh, [2] a Fall device (Fall data made by loading the real fall2026.html first), [3] a device
whose Spring card Eric marked submitted (must survive two reloads), [4] a 390px phone, [5] list rows from 360 to 1920px, [6] course-colored text on six views (with a filter, five calendar months) in both themes. The dates checked are
the course deadlines on Boris's Google Calendar (.boris/scripts/school_calendar_spring2027.py v2).
"""
import functools, http.server, json, pathlib, subprocess, sys, threading
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(__file__).resolve().parent.parent
LIVE = "https://notaneric.github.io/schoolwork/"
CAL_DATES = {  # calendar boris_key -> (item id, local due date)
    "para-ex1": ("para-exam1", "2027-02-18"), "para-ex2": ("para-exam2", "2027-04-15"),
    "4426ex1": ("lgst4426-exam1", "2027-04-04"), "4426rp1": ("lgst4426-rp1", "2027-04-18"),
    "4426rp2": ("lgst4426-rp2", "2027-04-25"), "4426rp34": ("lgst4426-rp34", "2027-05-01"),
    "engl-tp": ("engl-term-paper", "2027-05-03"), "4426final": ("lgst4426-final", "2027-05-10"),
    "4801mid": ("lgst4801-midquiz", "2027-02-24"), "4801final": ("lgst4801-final", "2027-05-04"),
}
CODES = ["PARA 1101", "CSCI 1701", "ENGL 2121", "LGST 4801", "LGST 4426"]
results = []


def ok(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  [{detail}]"))


def serve(root):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


# Every visible list row: the title keeps >= 180px; in the grid the due label stays in its column; in the card
# layout the row buttons sit on the title's line (not a line of their own) and cover no other part of the row.
# Every visible element whose text takes a course color: its contrast against the backgrounds actually under it
# (tinted tags composited over the first opaque ancestor). Rows faded on purpose (done, missed) are skipped.
CONTRAST = """() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const col = c => {
    const m = c.match(/^rgba?\\(([^)]+)\\)/);
    if (m) { const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return [p[0] / 255, p[1] / 255, p[2] / 255, p.length > 3 ? p[3] : 1]; }
    cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data; return [d[0] / 255, d[1] / 255, d[2] / 255, d[3] / 255];
  };
  const lin = x => x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  const lum = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const bad = []; let worst = 99, n = 0;
  for (const el of document.querySelectorAll('.course-tag, .course-code, .course-stat-val, .prof-tag, .prof-badge, .cal-item, .filter-chip.active')) {
    if (!el.offsetParent || el.closest('.done, .missed') || !el.textContent.trim()) continue;
    if (/color:\\s*var\\(/.test(el.getAttribute('style') || '')) continue;  // Pending/Done counts use status colors
    const layers = [];
    for (let e = el; e; e = e.parentElement) { const c = col(getComputedStyle(e).backgroundColor); if (c[3] > 0) { layers.push(c); if (c[3] > 0.99) break; } }
    let bg = [1, 1, 1];
    for (const l of layers.reverse()) bg = bg.map((x, i) => l[3] * l[i] + (1 - l[3]) * x);
    const [a, b] = [lum(col(getComputedStyle(el).color)), lum(bg)].sort((x, y) => y - x);
    const r = (a + 0.05) / (b + 0.05);
    n++; worst = Math.min(worst, r);
    if (r < 4.5) bad.push(el.className.split(' ')[0] + ' ' + el.textContent.trim().slice(0, 10) + ' ' + r.toFixed(2));
  }
  return { bad, n, worst: +worst.toFixed(2) };
}"""


ROW_GEOMETRY = """() => {
  const bad = [];
  if (document.documentElement.scrollWidth > document.documentElement.clientWidth) bad.push('page scrolls sideways');
  // the longest label formatDue can print must fit the Due column too, not only the labels the data has today
  const g = [...document.querySelectorAll('.assignment-row')].find(x => x.offsetParent && getComputedStyle(x).display === 'grid');
  const gd = g && g.querySelector('.due-date'), gn = gd && gd.nextElementSibling;
  if (gd && gn) {
    const keep = gd.innerHTML;
    gd.textContent = 'Tomorrow, 12:30 PM';
    if (gd.getBoundingClientRect().right > gn.getBoundingClientRect().left - parseFloat(getComputedStyle(g).columnGap) + 0.5) bad.push('the longest due label (Tomorrow, 12:30 PM) leaves its column');
    gd.innerHTML = keep;
  }
  for (const r of [...document.querySelectorAll('.assignment-row')].filter(x => x.offsetParent)) {
    const t = r.querySelector('.assignment-title'), act = r.querySelector(':scope > .row-actions');
    const name = t ? t.textContent.trim().slice(0, 28) : '?';
    if (!t) { bad.push(name + ': no title'); continue; }
    const tr = t.getBoundingClientRect();
    if (tr.width < 180) bad.push(name + ': title ' + Math.round(tr.width) + 'px');
    if (getComputedStyle(r).display === 'grid') {
      const d = r.querySelector('.due-date'), n = d && d.nextElementSibling;
      if (d && n && d.getBoundingClientRect().right > n.getBoundingClientRect().left - parseFloat(getComputedStyle(r).columnGap) + 0.5) bad.push(name + ': due label leaves its column');
      for (const c of r.children)
        if (c !== t && c.offsetParent && c.scrollWidth > c.clientWidth + 1) bad.push(name + ': ' + String(c.className || c.tagName).slice(0, 20) + ' overflows its column');
    } else if (act) {
      const ar = act.getBoundingClientRect();
      if (ar.bottom <= tr.top || ar.top >= tr.bottom) bad.push(name + ': buttons off the title line');
      const btns = [...act.children].map(x => x.getBoundingClientRect()).filter(x => x.width);
      for (const c of r.children) {
        if (c === act || getComputedStyle(c).display === 'none') continue;
        const cr = c.getBoundingClientRect();
        if (!cr.width) continue;
        for (const b of btns)
          if (Math.min(b.right, cr.right) - Math.max(b.left, cr.left) > 0.5 && Math.min(b.bottom, cr.bottom) - Math.max(b.top, cr.top) > 0.5)
            bad.push(name + ': buttons cover ' + String(c.className || c.tagName).slice(0, 20));
      }
    }
  }
  return bad;
}"""


def main():
    control, live = "--control" in sys.argv, "--live" in sys.argv
    root = REPO
    if control:  # the Fall page in index.html's place
        root = pathlib.Path(sys.argv[sys.argv.index("--control") + 1]) if len(sys.argv) > sys.argv.index("--control") + 1 else None
        assert root and (root / "index.html").exists(), "--control needs a folder holding the Fall page as index.html"
    srv, base = (None, LIVE) if live else serve(root)
    with sync_playwright() as p:
        b = p.chromium.launch()

        def device(vw=1366):
            ctx = b.new_context(viewport={"width": vw, "height": 900})
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            return ctx, pg, errs

        def store(pg, key):
            return pg.evaluate(f"localStorage.getItem('{key}')")

        def views(pg):
            out = {}
            for v in ("dashboard", "list", "calendar", "courses", "instructors", "resources"):
                pg.evaluate(f"setView('{v}')")
                pg.wait_for_timeout(150)
                out[v] = pg.inner_text("body")
            return out

        # [1] fresh device
        ctx, pg, errs = device()
        pg.goto(base + "index.html")
        pg.wait_for_load_state("networkidle")
        db = json.loads(pg.evaluate("JSON.stringify(db)") or "{}")  # the page saves only on a change, so read its live state
        ok("[1] title says Spring 2027", "Spring 2027" in pg.title(), pg.title())
        ok("[1] five Spring courses seeded", [c["code"] for c in db.get("courses", [])] == CODES, [c.get("code") for c in db.get("courses", [])])
        ok("[1] 48 cards seeded, 8 without a date", len(db.get("assignments", [])) == 48 and
           sum(1 for a in db.get("assignments", []) if not a.get("dueDate")) == 8, len(db.get("assignments", [])))
        ok("[1] sidebar shows Spring 2027", pg.inner_text("#sidebar-semester").strip() == "Spring 2027", pg.inner_text("#sidebar-semester"))
        byid = {a["id"]: a for a in db.get("assignments", [])}
        miss = {k: v for k, v in CAL_DATES.items() if not byid.get(v[0]) or not str(byid[v[0]].get("dueDate", "")).startswith(v[1])}
        ok("[1] every calendar deadline is on a card with the same date", not miss, miss)
        statuses = set(pg.eval_on_selector_all("#f-status option", "o => o.map(x => x.value)"))
        ok("[1] every card uses a status the page offers", {a["status"] for a in byid.values()} <= statuses, statuses)
        types = set(pg.eval_on_selector_all("#f-type option", "o => o.map(x => x.value)"))
        ok("[1] every card uses a type the page offers", {a["type"] for a in byid.values()} <= types, types)
        ok("[1] the EITN presentation and its topic idea carry their window-start dates",
           str(byid.get("lgst4801-eitn", {}).get("dueDate", "")).startswith("2027-04-19") and
           str(byid.get("lgst4801-eitn-idea", {}).get("dueDate", "")).startswith("2027-03-22"))
        ok("[1] the PARA pre-test note says logging in does not count",
           "logging in to D2L does not count" in byid.get("para-pretest", {}).get("notes", ""))
        txt = views(pg)
        pg.evaluate("setView('calendar')")
        pg.wait_for_timeout(150)
        blank = pg.eval_on_selector_all(".cal-day.other-month .cal-day-num", "e => e.filter(x => !x.textContent.trim()).length")
        cells = pg.eval_on_selector_all(".cal-day.other-month .cal-day-num", "e => e.length")
        ok("[1] calendar cells from other months print their date", cells and not blank, f"{blank} of {cells} blank")
        pg.evaluate("setView('list')")
        pg.click("button.tab[onclick*=\"'all'\"]")
        pg.wait_for_timeout(150)
        labels = pg.eval_on_selector_all(".due-date", "e => e.map(x => x.textContent.trim())")
        ok("[1] list due labels print a 6:30 PM cutoff", any(l.endswith(", 6:30 PM") for l in labels), labels[:6])
        spill = pg.eval_on_selector_all(".assignment-row .due-date", "e => e.filter(x => { const n = x.nextElementSibling; return n && x.getBoundingClientRect().right > n.getBoundingClientRect().left + 0.5; }).map(x => x.textContent.trim())")
        ok("[1] 1366px: no due label runs into the next column", not spill, spill[:4])
        ok("[1] list due labels never print 11:59", not any("11:59" in l for l in labels), [l for l in labels if "11:59" in l][:3])
        ok("[1] no view says In person", not any("In person" in t for t in txt.values()))
        ok("[1] the oral presentation is tagged Live on Teams", "Live on Teams" in txt["list"])
        ok("[1] Deadline unknown panel lists the CSCI syllabus quiz", "deadline unknown" in txt["dashboard"].lower() and "syllabus quiz" in txt["dashboard"].lower())
        ok("[1] all five courses on the Courses view", all(c in txt["courses"] for c in CODES))
        ok("[1] all five instructors on the Instructors view", all(n in txt["instructors"] for n in
           ["France-Harris", "Aysha Rahman", "Matthew Carter", "Carolyn Walcott", "Brittney Walker"]))
        pg.evaluate("setView('resources')")
        pg.wait_for_timeout(150)
        ok("[1] Resources links the Fall archive", pg.locator("a[href='fall2026.html']").count() == 1)
        ok("[1] Resources no longer claims every date is on the calendar", "every due date" not in txt["resources"].lower())
        ok("[1] no Fall course anywhere", not any(("CHEM 1211" in t or "SCI 2900" in t) for t in txt.values()))
        ok("[1] no console errors", not errs, errs[:3])
        ctx.close()

        # [2] a Fall device: Fall data from the real archive page, then the Spring page
        ctx, pg, errs = device()
        pg.goto(base + "fall2026.html")
        pg.wait_for_load_state("networkidle")
        fall_before = store(pg, "boris_school_fall2026")
        pg.goto(base + "index.html")
        pg.wait_for_load_state("networkidle")
        fall_after = store(pg, "boris_school_fall2026")
        spring = json.loads(pg.evaluate("JSON.stringify(db)") or "{}")
        ok("[2] Fall data exists before the visit", bool(fall_before))
        ok("[2] the Spring page leaves Fall data byte-identical", fall_before == fall_after)
        ok("[2] the Spring page seeds its own key", len(spring.get("assignments", [])) == 48 and spring.get("meta", {}).get("semester") == "Spring 2027")
        pg.goto(base + "fall2026.html")
        pg.wait_for_load_state("networkidle")
        pg.evaluate("setView('courses')")
        ok("[2] the archive still shows the Fall courses", "CHEM 1211" in pg.inner_text("body") and "Fall 2026" in pg.title())
        ok("[2] no console errors", not errs, errs[:3])
        ctx.close()

        # [3] Eric's edit survives reloads (no migration may rewrite it)
        ctx, pg, errs = device()
        pg.goto(base + "index.html")
        pg.wait_for_load_state("networkidle")
        edited = pg.evaluate("""() => { const a = db.assignments.find(x => x.id === 'engl-syllabus-arch');
            if (!a) return false; a.status = 'submitted'; a.notes = 'mine'; save(db); return true; }""")
        ok("[3] the edit went through the page's own save()", edited)
        snap = []
        for _ in range(2):
            pg.reload()
            pg.wait_for_load_state("networkidle")
            d = json.loads(store(pg, "boris_school_spring2027") or "{}")
            a = next((x for x in d.get("assignments", []) if x["id"] == "engl-syllabus-arch"), {})
            snap.append((a.get("status"), a.get("notes"), len(d.get("assignments", []))))
        ok("[3] an edited card keeps its status and notes over two reloads", snap == [("submitted", "mine", 48)] * 2, snap)
        ok("[3] no console errors", not errs, errs[:3])
        ctx.close()

        # [4] phone width: no sideways scroll on any view
        ctx, pg, errs = device(390)
        pg.goto(base + "index.html")
        pg.wait_for_load_state("networkidle")
        wide = {}
        for v in ("dashboard", "list", "calendar", "courses", "instructors", "resources"):
            pg.evaluate(f"setView('{v}')")
            pg.wait_for_timeout(150)
            w = pg.evaluate("document.documentElement.scrollWidth")
            if w > 391:
                wide[v] = w
        ok("[4] 390px: no view scrolls sideways", not wide, wide)
        ok("[4] no console errors", not errs, errs[:3])
        ctx.close()
        # [5] list rows from phone to wide desktop
        geo = {}
        for vw in (360, 390, 820, 900, 1024, 1200, 1201, 1366, 1920):
            ctx, pg, _ = device(vw)
            pg.goto(base + "index.html")
            pg.wait_for_load_state("networkidle")
            pg.evaluate("setView('list')")
            pg.wait_for_timeout(200)
            bad = pg.evaluate(ROW_GEOMETRY)
            if bad:
                geo[vw] = bad[:3] + ([f"+{len(bad) - 3} more"] if len(bad) > 3 else [])
            ctx.close()
        ok("[5] rows at 360-1920px: titles >= 180px, columns hold their content, buttons on the title line covering nothing", not geo, geo)

        # [6] text in a course color keeps 4.5:1 on both themes
        ctx, pg, _ = device(1366)
        pg.goto(base + "index.html")
        pg.wait_for_load_state("networkidle")
        low, worst = {}, {}
        for theme in ("dark", "light"):
            if theme == "light":
                pg.evaluate("toggleTheme()")
            for v in ("dashboard", "list", "filtered", "courses", "instructors", "calendar"):
                pg.evaluate(f"setView('{'list' if v == 'filtered' else v}')")
                pg.wait_for_timeout(150)
                if v == "filtered":  # the active course chip takes the course color
                    pg.evaluate("setFilter((db.courses.find(c => c.code === 'CSCI 1701') || db.courses[0]).id)")
                    pg.wait_for_timeout(150)
                if v == "calendar":  # the course-start chips sit in January and March
                    rs = []
                    for _ in range(5):
                        pg.evaluate("calNav(1)")
                        pg.wait_for_timeout(120)
                        rs.append(pg.evaluate(CONTRAST))
                    pg.evaluate("calNav(-5)")
                    r = {"bad": [x for q in rs for x in q["bad"]], "n": sum(q["n"] for q in rs), "worst": min(q["worst"] for q in rs)}
                else:
                    r = pg.evaluate(CONTRAST)
                if v == "filtered":
                    pg.evaluate("setFilter('all')")
                worst[f"{theme}/{v}"] = (r["n"], r["worst"])
                if r["bad"] or not r["n"]:
                    low[f"{theme}/{v}"] = r["bad"][:3] or ["nothing checked"]
        ctx.close()
        print("    course-color text (count, worst ratio):", worst)
        ok("[6] course-colored text >= 4.5:1 on dark and light themes", not low, low)
        b.close()
    if srv:
        srv.shutdown()
    failed = [n for n, c in results if not c]
    print(f"{len(results) - len(failed)}/{len(results)} passed")
    if control:
        must = {"[1] title says Spring 2027", "[1] five Spring courses seeded", "[2] the Spring page seeds its own key"}
        broken = must - set(failed)
        print("CONTROL", "PASS: the Fall page fails the Spring checks" if not broken else f"BROKEN: these passed on the Fall page: {broken}")
        sys.exit(0 if not broken else 2)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
