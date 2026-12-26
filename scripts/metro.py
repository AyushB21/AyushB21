#!/usr/bin/env python3
"""Draws every sign, ticket and train on this profile. Standard library only.

  python3 scripts/metro.py              redraw everything
  python3 scripts/metro.py board NAME   give a visitor a seat, redraw the train
  python3 scripts/metro.py refresh      fetch new numbers, redraw the departures board

GitHub blocks web fonts inside README images, so text is drawn as outlines taken
from glyphs.json (Overpass and IBM Plex Mono, both SIL OFL).
"""
import json
import os
import re
import sys
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = json.loads((ROOT / "scripts" / "glyphs.json").read_text(encoding="utf-8"))
STATS, SEATS = ROOT / "data" / "stats.json", ROOT / "data" / "passengers.json"
USER, LEETCODE, FIRST_YEAR = "AyushB21", "ayushbh0612", 2022

WORK, STUDY, BUILD, STACK = "#8e3b9e", "#00995d", "#f2a900", "#1479c9"
THEMES = {
    "light": dict(bg="#f3f5f4", card="#ffffff", ink="#14213d", sub="#5a6478", rule="#d5dbe0", hub="#ffffff"),
    "dark": dict(bg="#161c2b", card="#1f273a", ink="#f3f6fb", sub="#a5b0c6", rule="#323c54", hub="#161c2b"),
}
# lighter line colours for the dark theme
NIGHT = {WORK: "#c06fd1", STUDY: "#25c285", BUILD: "#ffbe2e", STACK: "#4aa8f0"}


# ---------------------------------------------------------------- drawing kit

def width(s, size, font="regular"):
    f = FONTS[font]
    return sum(f["glyphs"][c][0] for c in s) * size / f["upm"]


def text(x, y, s, size, fill, font="regular", anchor="start"):
    f = FONTS[font]
    k = size / f["upm"]
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, size, font)
    out = []
    for c in s:
        advance, d = f["glyphs"][c]
        for op, args in re.findall(r"([MLHVQCZ])([^MLHVQCZ]*)", d):
            n = [float(v) for v in re.findall(r"-?\d+", args)]
            if op == "H":
                n = [x + n[0] * k]
            elif op == "V":
                n = [y - n[0] * k]
            else:
                n = [x + v * k if i % 2 == 0 else y - v * k for i, v in enumerate(n)]
            out.append(op + " ".join(f"{v:.1f}" for v in n))
        x += advance * k
    return f'<path fill="{fill}" d="{"".join(out)}"/>'


def save(name, w, h, title, body, css=""):
    (ROOT / "assets" / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{escape(title)}</title><style>{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        f"{body}</svg>\n", encoding="utf-8")


def themed(draw):
    for name, theme in THEMES.items():
        draw(name, theme, (lambda c: NIGHT[c]) if name == "dark" else (lambda c: c))


def panel(w, h, fill, r=10):
    return f'<rect width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


# ------------------------------------------------------------------- the map

def network(mode, t, line):
    ink, sub = t["ink"], t["sub"]
    routes = {WORK: "M60 262H790", STUDY: "M60 382H486L606 262",
              BUILD: "M60 152H260L322 214V452Q322 466 336 466H790", STACK: "M424 98H532L606 172V262L726 382H790"}
    css = "".join(
        f'.t{i}{{offset-path:path("{d}");offset-rotate:auto;animation:go {s}s cubic-bezier(.45,.05,.55,.95) infinite alternate}}'
        for i, (d, s) in enumerate(zip(routes.values(), (13, 15, 17, 12))))
    css += ("@keyframes go{0%,4%{offset-distance:0%}96%,100%{offset-distance:100%}}"
            ".pulse{animation:pulse 2.4s ease-out infinite;transform-box:fill-box;transform-origin:center}"
            "@keyframes pulse{from{transform:scale(.7);opacity:.6}to{transform:scale(2);opacity:0}}")
    b = panel(846, 560, t["bg"])
    b += text(40, 62, "Ayush Bhatt", 46, ink, "black") + text(41, 92, "Backend developer. I connect systems.", 19, sub)
    for c, d in routes.items():
        b += f'<path d="{d}" fill="none" stroke="{line(c)}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
    b += f'<circle class="pulse" cx="606" cy="262" r="18" fill="{line(WORK)}" opacity=".3"/>'
    for i in range(4):
        b += (f'<g class="t{i}"><rect x="-19" y="-7.5" width="38" height="15" rx="5" fill="{ink}"/>'
              f'<path d="M-12 0H-6M-1 0H5M10 0H14" stroke="{t["hub"]}" stroke-width="5"/></g>')

    def stop(x, y, c):
        return f'<circle cx="{x}" cy="{y}" r="8" fill="{t["hub"]}" stroke="{line(c)}" stroke-width="4"/>'

    def label(x, y, name, note="", anchor="middle"):
        return text(x, y, name, 17, ink, "bold", anchor) + (text(x, y + 18, note, 15, sub, anchor=anchor) if note else "")

    b += stop(90, 262, WORK) + label(74, 290, "PreProd Corp", "Intern, 2023", "start")
    b += stop(440, 262, WORK) + label(440, 290, "Rupeek", "Intern, 2025")
    b += stop(74, 382, STUDY) + label(64, 410, "VIT Bhopal", "2021", "start")
    b += stop(480, 382, STUDY) + label(480, 410, "B.Tech", "2025")
    b += stop(90, 152, BUILD) + label(74, 180, "ResQ", "2023", "start")
    b += stop(236, 152, BUILD) + label(212, 180, "Food demand", "2024")
    b += stop(480, 466, BUILD) + label(480, 494, "QR Buddy", "3 live events")
    b += stop(690, 466, BUILD) + label(690, 494, "Fridge Chef", "2026")
    b += stop(440, 98, STACK) + label(440, 80, "Java") + stop(524, 98, STACK) + label(530, 80, "Spring Boot")
    b += stop(606, 196, STACK) + label(624, 196, "Zeebe", "", "start") + stop(660, 316, STACK) + label(678, 318, "Kafka", "", "start")
    b += stop(732, 382, STACK) + label(732, 410, "SQS") + stop(790, 382, STACK) + label(790, 410, "AWS")
    for x, y, r in ((322, 382, 13), (606, 262, 18)):
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{t["hub"]}" stroke="{ink}" stroke-width="5"/>'
    b += label(344, 346, "SteagnoMask", "IEEE paper, 2025", "start")
    b += f'<circle cx="606" cy="262" r="7" fill="{line(WORK)}"/>'
    b += text(634, 227, "Rupeek Fintech", 21, ink, "black") + text(634, 247, "Software developer, now", 15, sub)
    x = 40
    for c, name in ((WORK, "Work"), (STUDY, "Study"), (BUILD, "Projects"), (STACK, "Stack")):
        b += f'<rect x="{x}" y="525" width="26" height="9" rx="4.5" fill="{line(c)}"/>' + text(x + 34, 535, name, 16, ink, "bold")
        x += 62 + width(name, 16, "bold")
    save(f"map-{mode}", 846, 560, "Career drawn as a metro map", b, css)


# --------------------------------------------------------- signs and headings

ICONS = {
    "portfolio": '<path d="M-8 -7H8V7H-8ZM-8 -2.5H8" />',
    "linkedin": '<path d="M-7 -2V7M-7 -7V-6.5M-1 7V-2M-1 2Q-1 -2 3 -2T7 2V7"/>',
    "leetcode": '<path d="M-3 -7L-9 0L-3 7M3 -7L9 0L3 7"/>',
    "email": '<path d="M-9 -6H9V6H-9ZM-9 -6L0 1L9 -6"/>',
}


def signs(mode, t, line):
    for key, name, c in (("portfolio", "Portfolio", WORK), ("linkedin", "LinkedIn", STACK),
                         ("leetcode", "LeetCode", BUILD), ("email", "Email", STUDY)):
        b = panel(204, 56, t["bg"], 8) + f'<path d="M0 48H204V48Q204 56 196 56H8Q0 56 0 48Z" fill="{line(c)}"/>'
        b += f'<g transform="translate(32 25)" fill="none" stroke="{t["ink"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</g>'
        b += text(56, 32, name, 21, t["ink"], "bold")
        save(f"sign-{key}-{mode}", 204, 62, name, b)


def headings(mode, t, line):
    for key, c, letter, title, note in (
            ("work", WORK, "W", "Work line", "Rupeek Fintech, Bangalore"),
            ("projects", BUILD, "P", "Projects line", "Five builds, tap a ticket to visit"),
            ("study", STUDY, "S", "Study line", "B.Tech in Computer Science, VIT Bhopal")):
        end = 74 + width(title, 32, "black") + 18
        b = f'<path d="M{end:.0f} 36H846" stroke="{line(c)}" stroke-width="9"/>'
        nw = width(note, 19)
        # the page behind is GitHub's own, so the note gets a plate of its own
        b += f'<rect x="{846 - nw - 58:.0f}" y="16" width="{nw + 34:.0f}" height="40" rx="8" fill="{t["bg"]}"/>' + text(846 - nw - 41, 43, note, 19, t["ink"])
        b += f'<circle cx="32" cy="36" r="28" fill="{line(c)}"/>' + text(32, 48, letter, 34, "#ffffff" if mode == "light" and c != BUILD else "#14213d", "black", "middle")
        b += text(74, 47, title, 32, t["ink"], "black")
        save(f"line-{key}-{mode}", 846, 72, f"{title}. {note}", b)


# ------------------------------------------------------------------ work line

def work(mode, t, line):
    stops = [
        ("Slot booking", "500+", "customers in two weeks", "Zeebe workflows, DTO layer and order data model"),
        ("e-Sign", "0", "sheets of paper", "Payment events trigger the signing provider"),
        ("Bulk uploads", "SQS", "gets only valid records", "Every GL ID is checked before it is published"),
        ("Safer releases", "City", "by city rollouts", "Flagsmith flags limit who sees a new feature"),
    ]
    c, step = line(WORK), 96
    css = (".train{animation:down 11s cubic-bezier(.5,0,.5,1) infinite}"
           "@keyframes down{0%,8%{transform:none}25%,33%{transform:translateY(96px)}50%,58%{transform:translateY(192px)}75%,92%{transform:translateY(288px)}100%{transform:none}}")
    b = panel(846, 400, t["bg"]) + f'<path d="M48 0V400" stroke="{c}" stroke-width="9"/>'
    for i, (name, big, unit, how) in enumerate(stops):
        y = 56 + i * step
        if i:
            b += f'<path d="M92 {y - 48}H814" stroke="{t["rule"]}" stroke-width="1.5"/>'
        b += f'<circle cx="48" cy="{y}" r="13" fill="{t["hub"]}" stroke="{t["ink"]}" stroke-width="5"/>'
        b += text(92, y - 2, name, 27, t["ink"], "black") + text(92, y + 26, how, 19, t["sub"])
        b += text(814, y + 2, big, 34, c, "black", "end") + text(814, y + 26, unit, 17, t["ink"], anchor="end")
    b += f'<g class="train"><rect x="39" y="36" width="18" height="40" rx="6" fill="{t["ink"]}"/><path d="M48 43v6M48 53v6M48 63v6" stroke="{t["hub"]}" stroke-width="8"/></g>'
    save(f"work-{mode}", 846, 400, "Work at Rupeek", b, css)


# -------------------------------------------------------------------- tickets

def feature(mode, t, line):
    c = line(BUILD)
    b = panel(846, 250, t["bg"]) + f'<path d="M10 0H14V250H10Q0 250 0 240V10Q0 0 10 0Z" fill="{c}"/>'
    b += text(40, 54, "SteagnoMask", 34, t["ink"], "black")
    for i, s in enumerate(("Makes it harder for AI models to", "learn from a creator's work without", "permission. Covers images, video,", "audio and text.")):
        b += text(40, 90 + i * 26, s, 20, t["sub"])
    b += f'<rect x="40" y="194" width="172" height="34" rx="17" fill="{c}"/>' + text(126, 217, "Published in IEEE", 17, "#14213d", "bold", "middle")
    css = ".drop{animation:drop 6s cubic-bezier(.6,0,.2,1) infinite;transform-box:fill-box;transform-origin:0 50%}"
    for i, (name, before, after) in enumerate((("Image classifier accuracy", 95, 40), ("Text sentiment accuracy", 76, 50))):
        y, full = 34 + i * 108, 420
        css += f"@keyframes d{i}{{0%,10%{{transform:scaleX({before / after:.4f})}}40%,92%{{transform:none}}100%{{transform:scaleX({before / after:.4f})}}}}.d{i}{{animation-name:d{i}}}"
        b += text(394, y + 18, name, 19, t["ink"], "bold")
        b += text(814, y + 18, f"{before}% to {after}%", 21, t["ink"], "black", "end")
        b += f'<rect x="394" y="{y + 32}" width="{full}" height="32" rx="4" fill="{t["rule"]}" opacity=".55"/>'
        b += f'<rect class="drop d{i}" x="394" y="{y + 32}" width="{full * after / 100:.0f}" height="32" rx="4" fill="{c}"/>'
        x = 394 + full * before / 100
        b += f'<path d="M{x:.0f} {y + 27}V{y + 69}" stroke="{t["ink"]}" stroke-width="2.5" stroke-dasharray="5 4"/>'
        b += text(x - 6, y + 86, "without SteagnoMask", 15, t["sub"], anchor="end")
    save(f"ticket-steagnomask-{mode}", 846, 250, "SteagnoMask", b, css)


def tickets(mode, t, line):
    c = line(BUILD)
    for key, name, desc, facts, action in (
            ("qrbuddy", "QR Buddy", ("QR tickets and attendance", "for live events"), "3 events, 500+ people each", "See it"),
            ("fridge", "Fridge Chef", ("Photograph your fridge, get", "a ten minute recipe"), "React, Vite, Gemini", "Open app"),
            ("fooddemand", "Food demand", ("Team pipeline that forecasts", "what kitchens will need"), "100K+ samples, Kafka, Spark", "View code"),
            ("resq", "ResQ", ("Team app that helps agencies", "coordinate in a disaster"), "React Native, open source", "View code")):
        b = f'<path d="M10 0H407Q417 0 417 10V128A11 11 0 0 0 417 150V186Q417 196 407 196H10Q0 196 0 186V150A11 11 0 0 0 0 128V10Q0 0 10 0Z" fill="{t["bg"]}"/>'
        b += f'<path d="M20 139H397" stroke="{t["rule"]}" stroke-width="2.5" stroke-dasharray="2 8" stroke-linecap="round"/>'
        b += f'<path d="M24 32H52" stroke="{c}" stroke-width="9" stroke-linecap="round"/><circle cx="38" cy="32" r="8" fill="{t["hub"]}" stroke="{t["ink"]}" stroke-width="4"/>'
        b += text(66, 41, name, 27, t["ink"], "black")
        for i, s in enumerate(desc):
            b += text(24, 80 + i * 26, s, 20, t["sub"])
        b += text(24, 175, facts, 17, t["ink"], "bold")
        aw = width(action, 17, "bold") + 28
        b += f'<rect x="{397 - aw:.0f}" y="152" width="{aw:.0f}" height="33" rx="16.5" fill="{c}"/>' + text(397 - aw / 2, 174.5, action, 17, "#14213d", "bold", "middle")
        save(f"ticket-{key}-{mode}", 417, 204, name, b)


def certificates(mode, t, line):
    c = line(STUDY)
    for key, issuer, rows in (("cloud", "Google Cloud", ("Digital Leader",)),
                              ("pm", "Google", ("Project Management",)),
                              ("postman", "Postman", ("API Student Expert",))):
        b = panel(273, 112, t["bg"]) + f'<path d="M0 82H273" stroke="{c}" stroke-width="7"/><circle cx="36" cy="82" r="10" fill="{t["hub"]}" stroke="{t["ink"]}" stroke-width="4.5"/>'
        b += text(22, 32, issuer, 17, t["sub"]) + text(22, 58, rows[0], 22, t["ink"], "black")
        save(f"pass-{key}-{mode}", 273, 118, f"{issuer} {rows[0]}", b)


# ----------------------------------------------------------- departures board

def board():
    s = json.loads(STATS.read_text(encoding="utf-8"))
    rows = [(s["contributions"], BUILD, "GitHub contributions", "since Dec 2022"),
            (s["active_days"], STUDY, "Active days on GitHub", f"best year: {s['best_year']}"),
            (s["solved"], STACK, "LeetCode problems", f"{s['hard']} of them hard"),
            (s["streak"], WORK, "Day streak on LeetCode", "longest run"),
            (500, BUILD, "Customers booked slots", "500+ in two weeks")]
    tiles = max(3, max(len(str(r[0])) for r in rows))
    left = 32 + tiles * 43 + 19
    css = ".f{animation:f .6s ease-in-out;transform-box:fill-box;transform-origin:center}@keyframes f{45%{transform:scaleY(.05)}}"
    b = panel(846, 398, "#10141d") + text(32, 48, "Departures", 27, "#fff", "black") + text(814, 47, "GitHub numbers refresh daily", 17, "#9aa5ba", anchor="end")
    for i, (n, c, name, note) in enumerate(rows):
        y = 72 + i * 62
        for j, ch in enumerate(str(n).rjust(tiles)):
            x = 32 + j * 43
            b += (f'<g class="f" style="animation-delay:{.3 + i * .18 + j * .08:.2f}s"><rect x="{x}" y="{y}" width="39" height="50" rx="4" fill="#1d2330"/>'
                  + (text(x + 19.5, y + 38, ch, 38, "#ffc53d", "flap", "middle") if ch != " " else "")
                  + f'<path d="M{x} {y + 25}h39" stroke="#10141d" stroke-width="2"/></g>')
        b += f'<rect x="{left}" y="{y + 16}" width="26" height="18" rx="4" fill="{NIGHT[c]}"/>'
        b += text(left + 42, y + 33, name, 23, "#fff", "bold") + text(814, y + 33, note, 19, "#b8c1d3", anchor="end")
        if i < 4:
            b += f'<path d="M{left} {y + 56}H814" stroke="#1d2330"/>'
    save("board", 846, 398, "Departures board: " + ", ".join(f"{r[2]} {r[0]}" for r in rows), b, css)


# -------------------------------------------------------------- the passengers

def train(mode, t, line):
    names = json.loads(SEATS.read_text(encoding="utf-8"))
    css = ".rail{animation:rail 1.6s linear infinite}@keyframes rail{to{transform:translateX(-36px)}}"
    b = f'<clipPath id="c">{panel(846, 330, "#fff")}</clipPath><g clip-path="url(#c)">{panel(846, 330, t["bg"])}'
    count = f"{len(names)} on board so far" if len(names) > 1 else "1 on board so far" if names else "Every seat is free"
    b += text(32, 48, "Passengers", 27, t["ink"], "black") + text(814, 47, count, 19, t["sub"], anchor="end")
    for r, c in enumerate((WORK, STUDY)):
        y = 74 + r * 124
        b += f'<path d="M-40 {y + 101}H900" stroke="{t["sub"]}" stroke-width="3"/>'
        b += f'<path class="rail" d="M-36 {y + 108}H920" stroke="{t["sub"]}" stroke-width="7" stroke-dasharray="8 28" opacity=".6"/>'
        b += f'<path d="M-20 {y}H770Q800 {y} 812 {y + 34}L822 {y + 74}Q824 {y + 88} 810 {y + 88}H-20Z" fill="{line(c)}"/>'
        b += f'<path d="M-20 {y + 70}H821" stroke="#ffffff" stroke-width="4" opacity=".55"/>'
        b += f'<path d="M762 {y + 14}Q782 {y + 14} 790 {y + 34}L795 {y + 54}H752V{y + 14}Z" fill="#10141d"/>'
        for x in (64, 128, 330, 394, 596, 660):
            b += f'<circle cx="{x}" cy="{y + 92}" r="8" fill="#10141d"/>'
        for j in range(4):
            i, x = r * 4 + j, 20 + j * 182
            who = names[i] if i < len(names) else None
            b += f'<rect x="{x}" y="{y + 13}" width="170" height="43" rx="7" fill="{"#fff6d6" if who else "#10141d"}"/>'
            if who:
                size, shown = 19, who
                while width(shown, size, "bold") > 152 and size > 15:
                    size -= 1
                while width(shown, size, "bold") > 152:
                    shown = shown.rstrip("…")[:-1] + "…"
                b += text(x + 85, y + 41, shown, size, "#14213d", "bold", "middle")
            else:
                b += text(x + 85, y + 41, "free seat", 18, "#8f9ab0", anchor="middle")
    save(f"train-{mode}", 846, 330, "Passengers: " + (", ".join(names[:8]) or "every seat is free"), b + "</g>", css)


# ----------------------------------------------------------------------- jobs

def ask(url, query, variables, headers=None):
    req = urllib.request.Request(url, json.dumps({"query": query, "variables": variables}).encode(),
                                 {"Content-Type": "application/json", "User-Agent": USER, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]


def refresh():
    s, years = json.loads(STATS.read_text(encoding="utf-8")), {}
    active = 0
    for y in range(FIRST_YEAR, date.today().year + 1):
        cal = ask("https://api.github.com/graphql",
                  "query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b)"
                  "{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}",
                  {"u": USER, "a": f"{y}-01-01T00:00:00Z", "b": f"{y}-12-31T23:59:59Z"},
                  {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})["user"]["contributionsCollection"]["contributionCalendar"]
        years[y] = cal["totalContributions"]
        active += sum(d["contributionCount"] > 0 for w in cal["weeks"] for d in w["contributionDays"])
    s.update(contributions=sum(years.values()), active_days=active, best_year=max(years, key=years.get))
    try:
        user = ask("https://leetcode.com/graphql",
                   "query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}}", {"u": LEETCODE})["matchedUser"]
        solved = {d["difficulty"]: d["count"] for d in user["submitStatsGlobal"]["acSubmissionNum"]}
        s.update(solved=solved["All"], hard=solved["Hard"])
    except Exception as error:  # LeetCode may refuse robots: keep the last known numbers
        print("LeetCode skipped:", error)
    STATS.write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")


def seat(name):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", name):
        sys.exit("not a GitHub username")
    names = [n for n in json.loads(SEATS.read_text(encoding="utf-8")) if n.lower() != name.lower()]
    SEATS.write_text(json.dumps([name] + names, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else "all"
    if job == "board":
        seat(sys.argv[2])
        themed(train)
    elif job == "refresh":
        refresh()
        board()
    else:
        for draw in (network, signs, headings, work, feature, tickets, certificates, train):
            themed(draw)
        board()
