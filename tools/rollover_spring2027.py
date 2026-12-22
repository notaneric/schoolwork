"""Roll the dashboard over from Fall 2026 to Spring 2027.

  python tools/rollover_spring2027.py

Reads the final Fall 2026 page from git (FALL_COMMIT), writes it unchanged to fall2026.html (the archive,
still on its own localStorage key boris_school_fall2026), and writes index.html as the Spring 2027 page:
new key boris_school_spring2027, the five Spring courses and their D2L items, instructor intel, an empty
Resources view, and no Fall migrations. Every splice asserts its anchor, so a changed source fails loudly.

Sources (read 2026-12-21): the registration schedule PDF and live class search (sections, CRNs, PARA 1101
meets Thu 6:30-9:00 PM), the five Simple Syllabus docs for Spring 2027, and CSU academic calendar v4.
Dates match Boris's calendar script (.boris/scripts/school_calendar_spring2027.py, v2).
"""
import json, re, subprocess, sys, pathlib
from datetime import datetime
from zoneinfo import ZoneInfo

REPO = pathlib.Path(__file__).resolve().parent.parent
FALL_COMMIT = "c198dea"  # Fall 2026 v18, the last Fall page
ET = ZoneInfo("America/New_York")


def due(d, hm="23:59"):
    """Eastern-time ISO string with the right offset (EST to Mar 13, EDT from Mar 14)."""
    return datetime.fromisoformat(f"{d}T{hm}:00").replace(tzinfo=ET).isoformat()


def item(id_, course, typ, title, d, notes, prio="medium", hm="23:59"):
    return {"id": id_, "title": title, "courseId": course, "type": typ, "dueDate": due(d, hm) if d else None,
            "priority": prio, "status": "todo", "weight": None, "notes": notes}


NO_TIME = "The syllabus gives the date but no time, so check the D2L dropbox for the exact cutoff."
LATE_ENGL = "Late work loses 10 points a day and is zero after three days."
PARA_DUE = "Due on D2L before class, 6:30 PM. Late work loses 10% a day and is zero after three days."
D2L_DATE = "The posted syllabus is still the Fall 2026 copy, so the Spring date is only in D2L. Read it there once the course opens Jan 9."

COURSES = [
    {"id": "para1101", "code": "PARA 1101", "name": "Introduction to Law & Ethics", "color": "#60A5FA",
     "instructor": "Antoinette France-Harris", "schedule": "Thu 6:30-9:00 PM, live on Teams", "room": "CSU Online / CRN 29132",
     "desc": "The legal system, the roles of attorneys and paralegals, case analysis, civil and criminal law, and legal ethics. Meets live on Microsoft Teams; no textbook."},
    {"id": "csci1701", "code": "CSCI 1701", "name": "Cybersecurity Essentials", "color": "#34D399",
     "instructor": "Aysha Rahman", "schedule": "Online, asynchronous", "room": "CSU Online / CRN 32236",
     "desc": "Security fundamentals through a required zyBooks eBook with labs, plus weekly quizzes, a midterm and a final, all in D2L."},
    {"id": "engl2121", "code": "ENGL 2121", "name": "British Literature I", "color": "#FB923C",
     "instructor": "Matthew Carter", "schedule": "Online, asynchronous", "room": "CSU Online / CRN 29594",
     "desc": "British writing from the medieval period to the 18th century, from the Metrical Charms through Shakespeare to Equiano. Seven projects and a term paper, no exams; every text is free online."},
    {"id": "lgst4801", "code": "LGST 4801", "name": "Communication Law & Ethics", "color": "#F472B6",
     "instructor": "Carolyn Walcott", "schedule": "Online, asynchronous", "room": "CSU Online / CRN 32397",
     "desc": "First Amendment law and media ethics (cross-listed as CMS 3400): libel, privacy, copyright and ethical reasoning, through forums, a film analysis, a recorded presentation and two D2L exams."},
    {"id": "lgst4426", "code": "LGST 4426", "name": "Constitutional Law II: Civil Liberties", "color": "#C084FC",
     "instructor": "Brittney Walker", "schedule": "Online, asynchronous, Mar 15 to May 11", "room": "CSU Online / CRN 29168",
     "desc": "Civil liberties under the Bill of Rights: religion, speech and assembly, the Second and Fourth Amendments, due process and equal protection. An 8-week second-session course (cross-listed as POLS 4426)."},
]

TOPICS = [
    {"id": "lgst4426-start", "courseId": "lgst4426", "label": "LGST 4426", "title": "Constitutional Law II opens: 8 weeks, Mar 15 to May 11", "startsDate": "2027-03-15"},
]

ITEMS = [
    # PARA 1101: syllabus course schedule (Thursday class nights, 6:30 PM cutoffs, exams by 9 PM)
    item("para-pretest", "para1101", "quiz", "Pre-test and course readiness survey (ungraded)", "2027-01-21",
         "Ungraded, no notes. Due at the 4 PM no-show deadline: the syllabus counts you as present only once you complete an assignment, and logging in to D2L does not count. Do it the first week.", "high", "16:00"),
    item("para-resume-appt", "para1101", "assignment", "Resume critique: proof of Career Office appointment (5%)", "2027-01-28",
         "Book an appointment with the Career and Professional Development Office, then submit proof to D2L by 6:30 PM. The written critique follows on Feb 25.", hm="18:30"),
    item("para-a1", "para1101", "assignment", "Assignment 1 (6%)", "2027-02-04", "Covers the Week 3 lesson (the legal and paralegal professions, paralegal employment). " + PARA_DUE, hm="18:30"),
    item("para-a2", "para1101", "assignment", "Assignment 2 (6%)", "2027-02-11", PARA_DUE, hm="18:30"),
    item("para-exam1", "para1101", "exam", "Exam 1 (20%)", "2027-02-18",
         "Online in D2L with Respondus and a webcam, open notes (your slides and notes). Covers the Weeks 1-5 materials. No class that night. Once you start you are locked in, with no extra time after a dropped connection.", "high", "21:00"),
    item("para-resume-critique", "para1101", "assignment", "Resume critique: written submission (5%)", "2027-02-25", PARA_DUE, hm="18:30"),
    item("para-a3", "para1101", "assignment", "Assignment 3 (6%)", "2027-03-04", PARA_DUE, hm="18:30"),
    item("para-a4", "para1101", "assignment", "Assignment 4 (6%)", "2027-03-25", PARA_DUE, hm="18:30"),
    item("para-a5", "para1101", "assignment", "Assignment 5 (6%)", "2027-04-08", PARA_DUE, hm="18:30"),
    item("para-exam2", "para1101", "exam", "Exam 2 (25%)", "2027-04-15",
         "Online in D2L with Respondus and a webcam, open notes (your slides and notes). Covers the Weeks 7-12 materials. No class that night. Once you start you are locked in, with no extra time after a dropped connection.", "high", "21:00"),
    item("para-oral", "para1101", "presentation", "Oral presentation (15%)", "2027-04-22",
         "Slides go to D2L by 6:30 PM on Apr 22. Presentations are given live in the Teams class on Apr 22 and Apr 29; the syllabus gives no per-student date, so ask which night is yours.", "high", "18:30"),
    item("para-posttest", "para1101", "quiz", "Post-test and end-of-course surveys", "2027-04-29", "In D2L, during the last class week. The syllabus gives no weight.", hm="18:30"),
    # CSCI 1701: the posted syllabus is a Fall 2026 copy, so no Spring dates exist yet
    item("csci-syllabus-quiz", "csci1701", "quiz", "Syllabus quiz", None,
         "A graded quiz taken in D2L during the first week of the semester, per the syllabus (Jan 9 to 15 this term). In the Fall copy it plus a discussion post was the no-show requirement; the Spring no-show deadline is Jan 21 at 4 PM. " + D2L_DATE, "high"),
    item("csci-quizzes", "csci1701", "quiz", "Weekly quizzes (30%)", None, "Open book, in D2L. No make-up or alternate quizzes. " + D2L_DATE),
    item("csci-labs", "csci1701", "assignment", "zyBooks homework and labs (15%)", None,
         "Done in the zyBooks eBook (required purchase). The syllabus shows the Fall 2026 zyBook code, so get the Spring code from D2L. Late work is not accepted unless an item says otherwise."),
    item("csci-discussions", "csci1701", "assignment", "Discussion posts (5%)", None, D2L_DATE),
    item("csci-midterm", "csci1701", "exam", "Midterm exam (25%)", None,
         "Open book in D2L; Respondus LockDown Browser with Monitor may be used. A make-up only in grave circumstances. " + D2L_DATE, "high"),
    item("csci-final", "csci1701", "exam", "Final exam (25%)", None,
         "Open book in D2L. Miss it and you must request an incomplete within 24 hours. " + D2L_DATE, "high"),
    # ENGL 2121: project dates from the syllabus grade list and schedule; no due times stated
    item("engl-syllabus-arch", "engl2121", "project", "Syllabus Archaeology project (10 pts)", "2027-01-15",
         "The Week 1 assignment, and it counts as showing up before the Jan 21 no-show deadline. " + NO_TIME + " " + LATE_ENGL, "high"),
    item("engl-metrical", "engl2121", "project", "Metrical Charms project (10 pts)", "2027-01-29", NO_TIME + " " + LATE_ENGL),
    item("engl-translation", "engl2121", "project", "Translation project (20 pts)", "2027-02-12", NO_TIME + " " + LATE_ENGL, "high"),
    item("engl-chavesia", "engl2121", "project", "Chavesia project (10 pts)", "2027-02-26", NO_TIME + " " + LATE_ENGL),
    item("engl-shakespeare", "engl2121", "project", "Shakespeare project (10 pts)", "2027-03-05",
         "Romeo and Juliet is read on MyShakespeare, which needs a sign-up. " + NO_TIME + " " + LATE_ENGL),
    item("engl-gender-wars", "engl2121", "project", "Gender Wars project (10 pts)", "2027-04-02", NO_TIME + " " + LATE_ENGL),
    item("engl-equiano", "engl2121", "project", "Equiano project (10 pts)", "2027-04-30", NO_TIME + " " + LATE_ENGL),
    item("engl-term-paper", "engl2121", "project", "Term paper (20 pts)", "2027-05-03",
         "Graded papers cannot be revised, so the first submission is the grade. " + NO_TIME + " " + LATE_ENGL, "high"),
    # LGST 4801: syllabus schedule; forums cannot be made up
    item("lgst4801-noshow-forum", "lgst4801", "assignment", "News reflection forum, the no-show assignment (5 pts)", "2027-01-21",
         "The syllabus gives Jan 21 with no time; the university's no-show cutoff is 4 PM, so post by then.", "high", "16:00"),
    item("lgst4801-forum1", "lgst4801", "assignment", "Discussion forum 1 (3 pts)", "2027-01-24", "Forums cannot be made up after the deadline. " + NO_TIME),
    item("lgst4801-forum2", "lgst4801", "assignment", "Discussion forum 2 (3 pts)", "2027-02-14", "Forums cannot be made up after the deadline. " + NO_TIME),
    item("lgst4801-midquiz", "lgst4801", "quiz", "Mid-semester quiz, Weeks 1-6 (20 pts)", "2027-02-24",
         "Multiple choice and true/false in D2L, open Feb 21 to Feb 24. The exact closing time is set in D2L.", "high"),
    item("lgst4801-film", "lgst4801", "assignment", "First Amendment screen analysis (10 pts)", None,
         "A 3 to 5 page analysis of a film. The syllabus schedule gives no due date; check the D2L dropbox."),
    item("lgst4801-eitn-idea", "lgst4801", "assignment", "Ethics in the News: topic idea", "2027-03-22",
         "The syllabus says ideas go to the assigned folder by week 10 (Mar 22 to 28) with no exact day, so this card uses the first day. Check the folder for the real cutoff."),
    item("lgst4801-forum3", "lgst4801", "assignment", "Discussion forum 3 (3 pts)", "2027-04-05", "Forums cannot be made up after the deadline. " + NO_TIME),
    item("lgst4801-forum4", "lgst4801", "assignment", "Ethics critique and discussion forum 4 (3 pts)", "2027-04-11", "Forums cannot be made up after the deadline. " + NO_TIME),
    item("lgst4801-eitn", "lgst4801", "project", "Ethics in the News presentation, recorded (20 pts)", "2027-04-19",
         "PowerPoint plus an on-camera recording (Kaltura My Media or similar), alone or in a group of up to three. The schedule says presentations and recordings are due the week of Apr 19 to 25 with no exact day, so this card uses Apr 19. Check D2L for the real cutoff.", "high"),
    item("lgst4801-code", "lgst4801", "assignment", "Personal code of ethics (10 pts)", "2027-04-25", NO_TIME),
    item("lgst4801-forum5", "lgst4801", "assignment", "Discussion forum 5 (3 pts)", None,
         "The grade table counts five forums but the schedule dates only four. Find this one in D2L."),
    item("lgst4801-final", "lgst4801", "exam", "Final exam (20 pts)", "2027-05-04",
         "Multiple choice and true/false in D2L, open May 1 to May 4, before finals week. The exact closing time is set in D2L.", "high"),
    # LGST 4426: 8-week second session, due times as stated
    item("lgst4426-quiz1", "lgst4426", "quiz", "Quiz 1", "2027-03-21", "Listed for 3/21 at 11:59 PM in the syllabus; confirm it in D2L."),
    item("lgst4426-syllabus-quiz", "lgst4426", "quiz", "Syllabus quiz", "2027-03-24", "This is the no-show check for the 8-week session.", "high", "16:00"),
    item("lgst4426-exam1", "lgst4426", "exam", "Exam 1, Modules 1-3", "2027-04-04",
         "Open book and notes, Respondus LockDown Browser. Make-ups are discouraged; email her ahead of any conflict.", "high"),
    item("lgst4426-rp1", "lgst4426", "project", "Research project Part 1", "2027-04-18",
         "The research project is 100 of 400 points, in four parts. The syllabus also lists Part 1 under Apr 25 once; go by Apr 18.", "high"),
    item("lgst4426-quiz2", "lgst4426", "quiz", "Quiz 2", "2027-04-18", "Due the same night as research Part 1."),
    item("lgst4426-rp2", "lgst4426", "project", "Research project Part 2", "2027-04-25", "Second of the four research parts.", "high"),
    item("lgst4426-disc", "lgst4426", "assignment", "Discussion post", "2027-04-25", "The schedule lists a discussion due the same night as research Part 2."),
    item("lgst4426-rp34", "lgst4426", "project", "Research project Parts 3 and 4", "2027-05-01", "The last two research parts, due together.", "high"),
    item("lgst4426-quiz3", "lgst4426", "quiz", "Quiz 3", "2027-05-01", "Due the same night as research Parts 3 and 4."),
    item("lgst4426-final", "lgst4426", "exam", "Final exam, Modules 8-12", "2027-05-10",
         "Open book and notes, Respondus LockDown Browser. Due by 11:59 PM.", "high"),
]

PROFS = [
    {"courseId": "para1101", "name": "Antoinette France-Harris, J.D.", "title": "PARA 1101 instructor",
     "tags": ["LIVE ON TEAMS", "THU 6:30 PM", "WEBCAM FOR EXAMS", "NO TEXTBOOK"],
     "alerts": [
         ("NO-SHOW", "Complete an assignment by 4 PM Jan 21; the ungraded pre-test is the first one. The syllabus says logging in does not count, so do not rely on attending the Jan 14 class alone"),
         ("NO CLASS", "Feb 18 and Apr 15 are exam nights: no class, and the exam is due in D2L by 9 PM. Mar 11 is spring break"),
         ("EXAMS", "Two open-notes exams in D2L through Respondus with a webcam. Once you start you are locked in, and a dropped connection gets no extra time"),
         ("ATTENDANCE", "Expected at every Teams class. She does not give notes to anyone who misses class or comes late"),
         ("LATE WORK", "Minus 10% a day, zero after three calendar days. An excused absence needs third-party documentation"),
     ],
     "policies": [
         ("Grading", "Exam 1 20%, Exam 2 25%, five assignments 30% (6% each), resume critique appointment 5% and written critique 5%, oral presentation 15%."),
         ("AI", "Yellow, restricted: no AI tools unless she permits them for a specific assignment, and any use must be disclosed."),
         ("Materials", "No textbook. PowerPoints, articles and videos are in the weekly D2L lessons. You need a webcam and Respondus for the exams."),
         ("Contact", "AntoinetteFrance-Harris@clayton.edu, 678-466-4810. Replies in 24 to 48 hours on weekdays, 72 over weekends (Friday included). Office hours Tuesdays 9:00 to 1:30 in Clayton Hall T-109A, or on Teams, by appointment."),
         ("Next courses", "You need a C or better here before you can take other PARA or LGST classes; below a C means retaking PARA 1101."),
     ]},
    {"courseId": "csci1701", "name": "Aysha Rahman", "title": "CSCI 1701 instructor",
     "tags": ["ONLINE", "ASYNCHRONOUS", "ZYBOOKS", "NO AI"],
     "alerts": [
         ("STALE SYLLABUS", "The posted syllabus is still a Fall 2026 copy (Fall zyBook code, an Aug 20 no-show date, September and December exams). Take every Spring date from D2L once the course opens Jan 9"),
         ("NO-SHOW", "In the Fall copy the no-show requirement was the syllabus quiz plus a discussion post. Expect the same by Jan 21 at 4 PM"),
         ("NO LATE WORK", "Late submissions are not accepted unless an item says otherwise, and there are no make-up or alternate quizzes"),
         ("NO AI", "AI is not allowed in this course"),
     ],
     "policies": [
         ("Grading", "Quizzes 30%, homework and labs 15%, discussion posts 5%, midterm 25%, final 25%."),
         ("Exams", "Open book, in D2L. Respondus LockDown Browser with Monitor may be used. Miss the final and you must request an incomplete within 24 hours; a midterm make-up only in grave circumstances."),
         ("Materials", "Required: Cybersecurity Essentials, zyBooks (ISBN 979-8-203-32789-5), bought online or at the bookstore. Use the Spring code from D2L, not the Fall one in the syllabus. Optional: the CompTIA Security+ guide."),
         ("Contact", "AyshaRahman@clayton.edu (not D2L email), 678-466-4407. Office hours Mon and Wed 2 to 5 PM in UC-331, or by appointment. Replies in 24 to 48 hours on weekdays, 72 over weekends."),
     ]},
    {"courseId": "engl2121", "name": "Matthew Carter", "title": "ENGL 2121 instructor",
     "tags": ["ONLINE", "ASYNCHRONOUS", "NO EXAMS", "FREE TEXTS"],
     "alerts": [
         ("LATE WORK", "Minus 10 points per calendar day, zero after three days. Work is late the minute the submission time passes"),
         ("NO REVISIONS", "Graded papers cannot be revised, so the first submission is the grade"),
         ("AI", "Yellow, restricted: no AI unless he permits it for an assignment (a few assignments may ask you to use one)"),
         ("NO-SHOW", "Submit the Syllabus Archaeology project (due Jan 15) and you count as present before the Jan 21 deadline"),
     ],
     "policies": [
         ("Grading", "100 points, no exams: Syllabus Archaeology 10, Metrical Charms 10, Translation 20, Chavesia 10, Shakespeare 10, Gender Wars 10, Equiano 10, term paper 20."),
         ("Materials", "Every text is free online through the D2L links. Romeo and Juliet is read on MyShakespeare, which needs a sign-up."),
         ("Contact", "MatthewCarter@clayton.edu, 678-466-4764, email preferred. Office hours Tue 11 to 2 and 3:30 to 5, Thu 11 to 2, in CAS G-110 E. Replies in 24 to 48 hours on weekdays, 72 over weekends."),
         ("Syllabus", "Some policy text is left over from Fall (an August no-show date, a Nov 30 deadline). The Spring schedule dates are the ones on this dashboard."),
     ]},
    {"courseId": "lgst4801", "name": "Carolyn Walcott", "title": "LGST 4801 instructor",
     "tags": ["ONLINE", "ASYNCHRONOUS", "CMS 3400", "NO AI WRITING"],
     "alerts": [
         ("NO-SHOW", "The news reflection forum (5 pts) is the no-show assignment: post it by Jan 21"),
         ("FORUMS", "Forums and peer feedback cannot be made up once the deadline passes. Missed work without a valid excuse is a zero"),
         ("EXAM WINDOWS", "Mid-semester quiz Feb 21 to 24, final May 1 to 4, both multiple choice and true/false in D2L. The final closes before finals week"),
         ("AI", "AI-generated answers are prohibited. You may use AI to polish your own writing, with an AI disclosure statement"),
     ],
     "policies": [
         ("Grading", "100 points: news reflection forum 5, five forums at 3 each, First Amendment screen analysis 10, mid-semester quiz 20, Ethics in the News presentation 20, personal code of ethics 10, final exam 20."),
         ("Presentation", "Ethics in the News: a PowerPoint plus an on-camera recording (Kaltura My Media or similar), alone or in a group of up to three, due the week of Apr 19 to 25."),
         ("Materials", "Media Ethics: Issues and Cases, 8th ed. (Patterson and Wilkins), under $25 online; the 9th edition works too. Other readings are free in D2L."),
         ("Contact", "CarolynWalcott@clayton.edu, 678-466-4746. Online office hours by appointment on Teams or Zoom. Replies in 24 to 48 hours on weekdays, 72 over weekends."),
     ]},
    {"courseId": "lgst4426", "name": "Brittney Walker", "title": "LGST 4426 instructor",
     "tags": ["ONLINE", "8 WEEKS", "MAR 15 TO MAY 11", "LOCKDOWN BROWSER"],
     "alerts": [
         ("STARTS MAR 15", "The 8-week second session runs Mar 15 to May 11, and the syllabus quiz (Mar 24, 4 PM) is the no-show check"),
         ("WITHDRAW BY APR 19", "The syllabus says Apr 19 and the registrar's calendar says Apr 22. Use the earlier date"),
         ("EXAMS", "Open book and notes, Respondus LockDown Browser. Exam 1 covers Modules 1 to 3 (Apr 4), the final Modules 8 to 12 (May 10). Make-ups are discouraged; email her ahead of any conflict"),
         ("NO AI", "No ChatGPT or other AI on discussions, projects or exams unless she says so"),
     ],
     "policies": [
         ("Grading", "400 points: exams 225, research project 100 (four parts), assignments, discussions and quizzes 75."),
         ("Research project", "Part 1 Apr 18, Part 2 Apr 25, Parts 3 and 4 May 1, each by 11:59 PM. The syllabus also lists Part 1 under Apr 25 once; Apr 18 is the safe date."),
         ("Attendance", "Asynchronous, so no attendance is taken, but log into D2L every week and work through each module."),
         ("Materials", "All free, in the D2L Content tab."),
         ("Contact", "BrittneyWalker@clayton.edu, email preferred. Office hours are virtual, set up by email. Replies in 24 to 48 hours on weekdays, 72 over weekends. The phone number in the syllabus is a placeholder."),
     ]},
]


def js(v):
    return json.dumps(v, ensure_ascii=False)


def data_block():
    rows = ",\n".join("  " + js(a) for a in ITEMS)
    topics = ",\n".join("  " + js(t) for t in TOPICS)
    courses = ",\n".join("      " + js(c) for c in COURSES)
    meta = js({"semester": "Spring 2027", "university": "Clayton State University",
               "lastSync": "2026-12-21T00:00:00.000Z", "d2l_url": "https://clayton.view.usg.edu"})
    return (
        "// Spring 2027: five fully online courses, 15 hours. Built 2026-12-21 by tools/rollover_spring2027.py from\n"
        "// the five Spring syllabi, the registration schedule and CSU academic calendar v4. A card is a D2L\n"
        "// submission or an exam; an item whose date only D2L knows carries dueDate null and shows under\n"
        "// \"Deadline unknown\". New items for an existing device go through a guarded block in migrate().\n"
        f"const SPRING27_TOPICS = [\n{topics}\n];\n\n"
        f"const SPRING27_ITEMS = [\n{rows}\n];\n\n"
        "function seed() {\n  return {\n    \"courses\": [\n" + courses + "\n    ],\n"
        "    \"topics\": [...SPRING27_TOPICS],\n"
        "    \"assignments\": [...SPRING27_ITEMS],\n"
        f"    \"meta\": {meta}\n  }};\n}}\n"
    )


MIGRATE = """function migrate() {
  if (!db.meta) db.meta = {};
  let dirty = false;

  // Spring 2027 starts clean: no migration blocks yet. Add each new one here behind its own
  // db.meta.<name>_v1 flag, skip ids already present, never overwrite an item Eric edited, and
  // bump MIGRATION_STAMP with every block.

  if (dirty) { db.meta.lastSync = new Date().toISOString(); save(db, MIGRATION_STAMP); }
}"""

TYPE_TAG = """// Spring 2027 is fully online, so exams are taken in D2L and render as ordinary exam cards. The PARA 1101
// oral presentation is the one item given live, in the Thursday Teams class, so it carries its own tag.
const LIVE_TYPES = new Set(['presentation']);
function typeBadge(a) {
  return LIVE_TYPES.has(a.type)
    ? `<span class="type-badge in-person" title="Given live in the Thursday Teams class.">Live on Teams</span>`
    : `<span class="type-badge">${a.type || 'other'}</span>`;
}
"""


def profs_block():
    out = ["  const PROFS = ["]
    for p in PROFS:
        out.append("    {")
        out.append(f"      courseId: {js(p['courseId'])},")
        out.append(f"      name: {js(p['name'])},")
        out.append(f"      title: {js(p['title'])},")
        out.append(f"      tags: {js(p['tags'])},")
        out.append("      alerts: [")
        out += [f"        {{ kw: {js(k)}, desc: {js(d)} }}," for k, d in p["alerts"]]
        out.append("      ],")
        out.append("      policies: [")
        out += [f"        {{ key: {js(k)}, val: {js(v)} }}," for k, v in p["policies"]]
        out.append("      ]")
        out.append("    },")
    out.append("  ];")
    return "\n".join(out)


def splice(src, start_anchor, end_anchor, new, include_end=False, after=0):
    assert src.count(start_anchor) == 1, f"start anchor not unique: {start_anchor[:60]!r} x{src.count(start_anchor)}"
    i = src.index(start_anchor)
    j = src.index(end_anchor, i + 1)
    if include_end:
        j += len(end_anchor)
    return src[:i] + new + src[j:], src[i:j]


def main():
    fall = subprocess.run(["git", "show", f"{FALL_COMMIT}:index.html"], cwd=REPO, capture_output=True,
                          check=True).stdout.decode("utf-8")
    assert "boris_school_fall2026" in fall and "<title>Boris Schoolwork (Fall 2026)</title>" in fall
    (REPO / "fall2026.html").write_bytes(fall.encode("utf-8"))

    s = fall
    s = s.replace("<title>Boris Schoolwork (Fall 2026)</title>", "<title>Boris Schoolwork (Spring 2027)</title>")
    assert s.count("const STORE_KEY = 'boris_school_fall2026';") == 1
    s = s.replace("const STORE_KEY = 'boris_school_fall2026';", "const STORE_KEY = 'boris_school_spring2027';")

    s, old_data = splice(s, "// CHEM 1211 Chapter 1 homework, announced", "\n// Every field a save changes gets a timestamp", data_block())
    assert old_data.count("function seed() {") == 1
    removed = set(re.findall(r"^const ([A-Z0-9_]+)\s*=", old_data, re.M))

    assert s.count("const MIGRATION_STAMP = 18;") == 1
    s = s.replace("const MIGRATION_STAMP = 18;", "const MIGRATION_STAMP = 1;  // the Spring 2027 page counts from 1")

    s, _ = splice(s, "function migrate() {", "\n// migrate() runs from boot() at the bottom", MIGRATE)
    s, _ = splice(s, "// Exams and the oral presentation are graded in the room", "function isMissed(a)", TYPE_TAG)
    s, _ = splice(s, "  const PROFS = [", "\n  ];", profs_block(), include_end=True)
    s, _ = splice(s, "  const COURSE_FILES = [", "\n  ];", "  const COURSE_FILES = [];", include_end=True)

    old_empty = ("return emptyState('No course materials yet',\n      'Syllabi and course files will appear here once Fall 2026 "
                 "materials are released and added. Your class times, rooms, and finals are already tracked in the Dashboard and Calendar.');")
    assert s.count(old_empty) == 1, "Resources empty state moved"
    s = s.replace(old_empty, "return emptyState('No course files yet',\n      'Handouts and lecture files get added here once D2L posts them (from Jan 9). "
                  "Dated deadlines are on the Dashboard and Calendar; any without a date yet are listed under \"Deadline unknown\" on the Dashboard. Last term is archived at "
                  "<a href=\"fall2026.html\" style=\"color:var(--accent-2)\">the Fall 2026 dashboard</a>.');")

    # Calendar: a cell from the next or previous month showed its items with no date number (Feb 4's
    # Assignment 1 sat in a blank January cell). Print "Feb 4" there.
    old_cell = "<div class=\"cal-day-num\">${isCurrentMonth ? dayNum : ''}</div>"
    assert s.count(old_cell) == 1, "calendar day-number cell moved"
    s = s.replace(old_cell, "<div class=\"cal-day-num\">${isCurrentMonth ? dayNum : date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</div>")
    # Due labels: a cutoff other than 11:59 PM (PARA's 6:30 PM, the 9 PM exams, 4 PM no-show items) prints.
    old_fmt = ("  if (cal === 1) return 'Tomorrow';\n  if (cal < 7) return `${cal}d`;\n"
               "  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });\n}")
    assert s.count(old_fmt) == 1, "formatDue tail moved"
    s = s.replace(old_fmt, "  // A cutoff other than 11:59 PM is part of the deadline (PARA's 6:30 PM, the 9 PM exams), so it prints.\n"
                  "  const at = (date.getHours() === 23 && date.getMinutes() === 59) ? ''\n"
                  "    : ', ' + date.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });\n"
                  "  if (cal === 1) return 'Tomorrow' + at;\n  if (cal < 7) return `${cal}d` + at;\n"
                  "  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) + at;\n}")
    # Visual passes 2 and 3: due labels carry a time, and the longest ("Tomorrow, 12:30 PM") is 156px, so the
    # Due column grows from 118px to 160px; "Live on Teams" is 84px, so the Type column grows from 72px to 92px and that badge pads 7px.
    # The grid then left titles 0-148px wide between 821 and 1024px and cut 12 of 48 at 1081px, so rows switch
    # to the card layout below 1200px, where the row buttons share the title's line (they used to wrap onto a
    # blank line). Dates printed in other-month calendar cells read as secondary; empty-state text keeps a measure.
    grid_old = "grid-template-columns: 22px minmax(0,1fr) 94px 72px 118px 76px 48px;"
    assert s.count(grid_old) == 2, "row and header grids moved"
    s = s.replace(grid_old, "grid-template-columns: 22px minmax(0,1fr) 94px 92px 160px 76px 48px;")
    badge_old = "  .type-badge.in-person { background: rgba(99,102,241,0.14); color: var(--accent-2); white-space: nowrap; text-transform: none; }\n"
    assert s.count(badge_old) == 1, "live badge rule moved"
    s = s.replace(badge_old, badge_old.replace("text-transform: none; }", "text-transform: none; padding: 3px 7px; }"))
    card_old = ("    .list-header { display: none; }\n"
                "    .assignment-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; }\n"
                "    .assignment-row > .assignment-title { flex: 1 1 100%; order: 1; white-space: normal; }\n"
                "    .assignment-row > .check-box { order: 0; }\n"
                "    .assignment-row .type-badge { display: none; }\n"
                "    .assignment-row .type-badge.in-person { display: inline-block; }\n")
    assert s.count(card_old) == 1, "phone row rules moved"
    s = s.replace(card_old, "")
    mq = "  @media (max-width: 820px) {\n"
    assert s.count(mq) == 1, "phone media query moved"
    s = s.replace(mq, "  @media (max-width: 1200px) {\n"
                  "    .list-header { display: none; }\n"
                  "    .assignment-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; }\n"
                  "    .assignment-row > .assignment-title { flex: 1 1 calc(100% - 50px); order: 1; white-space: normal; }\n"
                  "    .assignment-row > .row-actions { order: 2; }\n"
                  "    .assignment-row > .check-box { order: 0; }\n"
                  "    .assignment-row .type-badge { display: none; }\n"
                  "    .assignment-row .type-badge.in-person { display: inline-block; }\n"
                  "  }\n\n" + mq)
    cal_old = "  .cal-day.other-month { background: var(--bg); }\n"
    assert s.count(cal_old) == 1, "other-month rule moved"
    s = s.replace(cal_old, cal_old + "  .cal-day.other-month .cal-day-num { color: var(--faint); font-size: 10px; white-space: nowrap; }\n")
    es_old = "  .empty-state p { font-size: 13px; margin-bottom: 20px; }\n"
    assert s.count(es_old) == 1, "empty-state rule moved"
    s = s.replace(es_old, "  .empty-state p { font-size: 13px; margin: 0 auto 20px; max-width: 58ch; text-wrap: pretty; }\n")

    # Course colors are picked for the default dark theme; on the light theme they fell to 1.38-2.36:1. Every
    # place a course color becomes text also carries it as --cc. The light theme gives each Spring color a
    # picked darker shade of the same hue (worst 4.6:1, on the active filter chip over the page background); any other color, say
    # one Eric picks later, is mixed half-way toward the text color instead.
    for site in ('<span class="course-tag" style="background:${color}22;color:${color}">',
                 '<div class="course-code" style="color:${c.color}">',
                 '<div class="course-stat-val" style="color:${c.color}">',
                 '<span class="prof-tag" style="background:${color}20;color:${color}">',
                 '<span class="course-tag" style="background:${course.color}22;color:${course.color}">'):
        assert s.count(site) == 1, f"course color text site moved: {site}"
        var = site.rsplit("color:", 1)[1].rstrip('">')
        s = s.replace(site, site[:-2] + ";--cc:" + var + '">')
    for old, new in (('style="background:${color}18;color:${color};font-size:10px;', 'style="background:${color}18;color:${color};--cc:${color};font-size:10px;'),
                     ('style="background:${color}1A;color:${color};border:1px solid ${color}44"', 'style="background:${color}1A;color:${color};--cc:${color};border:1px solid ${color}44"'),
                     ("'border-color:'+c.color+';color:'+c.color:''", "'border-color:'+c.color+';color:'+c.color+';--cc:'+c.color:''")):
        assert s.count(old) == 1, f"course color text site moved: {old}"
        s = s.replace(old, new)
    lt = '  :root[data-theme="light"] .due-date.soon { color: #B45309; }\n'
    assert s.count(lt) == 1, "light theme rules moved"
    shades = {"#60A5FA": "#1D4ED8", "#34D399": "#006C4C", "#FB923C": "#AF2E00", "#F472B6": "#B80D59", "#C084FC": "#7E22CE"}
    assert set(shades) == {c["color"] for c in COURSES}, "a Spring course color has no light shade"
    s = s.replace(lt, lt + '  :root[data-theme="light"] [style*="--cc:"] { color: color-mix(in oklab, var(--cc) 50%, var(--text)) !important; }\n'
                  + "".join(f'  :root[data-theme="light"] [style*="--cc:{k}" i] {{ color: {v} !important; }}\n' for k, v in shades.items()))

    # Calendar chips are told apart by color alone; the hover title now names the course.
    old_tip = "onclick=\"openEditModal('${a.id}')\" title=\"${a.title}\">${a.title}</div>"
    assert s.count(old_tip) == 1, "calendar chip markup moved"
    s = s.replace(old_tip, "onclick=\"openEditModal('${a.id}')\" title=\"${course ? course.code + ': ' : ''}${a.title}\">${a.title}</div>")

    s, n = re.subn(r"\n[ \t]*<a href=\"chem1211-[^\"]+\"[\s\S]*?</a>", "", s)
    assert n == 4, f"expected 4 Fall study-game links, removed {n}"

    for name in sorted(removed):
        assert not re.search(rf"\b{name}\b", s), f"{name} was removed with the Fall data but is still referenced"
    for bad in ("chem1211", "sci2900", "boris_school_fall2026", "\u2014"):
        hits = [m.start() for m in re.finditer(re.escape(bad), s)]
        if bad == "\u2014":
            new_text = data_block() + profs_block() + MIGRATE + TYPE_TAG
            assert "\u2014" not in new_text, "em dash in new copy"
            continue
        assert not hits, f"{bad!r} still in the Spring page ({len(hits)}x)"
    (REPO / "index.html").write_bytes(s.encode("utf-8"))
    print(f"fall2026.html: {len(fall):,} chars (Fall v18 from {FALL_COMMIT}); index.html: {len(s):,} chars, "
          f"{len(COURSES)} courses, {len(ITEMS)} items ({sum(1 for a in ITEMS if not a['dueDate'])} undated), "
          f"{len(PROFS)} instructors; removed {len(removed)} Fall data constants")


if __name__ == "__main__":
    main()
