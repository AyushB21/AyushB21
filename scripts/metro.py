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

WORK, STUDY, BUILD, STACK = "#5b7291", "#6b8a7c", "#94826a", "#8b929d"
THEMES = {
    "light": dict(bg="#f6f7f9", card="#ffffff", ink="#1f2733", sub="#5c6675", rule="#dde1e6", hub="#f6f7f9", tile="#e9ecf0", glass="#dfe3e8", accent="#8a6420"),
    "dark": dict(bg="#11161e", card="#171d27", ink="#e6e9ee", sub="#929cab", rule="#262e3a", hub="#11161e", tile="#1a212c", glass="#0c1016", accent="#d8b572"),
}
# the same muted line colours, lifted for the dark theme
NIGHT = {WORK: "#8ba0bd", STUDY: "#86a698", BUILD: "#b3a287", STACK: "#77808e"}
# the departures board, the passenger train and the game stay bright
BRIGHT = {
    "light": {WORK: "#8e3b9e", STUDY: "#00995d", BUILD: "#f2a900", STACK: "#1479c9"},
    "dark": {WORK: "#c06fd1", STUDY: "#25c285", BUILD: "#ffbe2e", STACK: "#4aa8f0"},
}
LIVELY = {
    "light": dict(bg="#f3f5f4", ink="#14213d", sub="#5a6478"),
    "dark": dict(bg="#161c2b", ink="#f3f6fb", sub="#a5b0c6"),
}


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
    css = ('.t{offset-path:path("M74 382H486L606 262H790");offset-rotate:auto;animation:go 14s cubic-bezier(.45,.05,.55,.95) infinite}'
           "@keyframes go{0%,3%{offset-distance:0%;opacity:0}7%{opacity:1}62%,78%{offset-distance:74.5%}94%{opacity:1}100%{offset-distance:100%;opacity:0}}"
            ".pulse{animation:pulse 3.6s ease-out infinite;transform-box:fill-box;transform-origin:center}"
            "@keyframes pulse{from{transform:scale(.8);opacity:.35}to{transform:scale(1.8);opacity:0}}")
    b = panel(846, 560, t["bg"])
    b += text(40, 62, "Ayush Bhatt", 46, ink, "black") + text(41, 92, "Backend developer. I connect systems.", 20, ink) + text(41, 117, "From campus projects to live loan workflows.", 17, sub)
    for c, d in routes.items():
        b += f'<path d="{d}" fill="none" stroke="{line(c)}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    b += f'<circle class="pulse" cx="606" cy="262" r="18" fill="{t["accent"]}" opacity=".25"/>'
    b += (f'<g class="t"><rect x="-17" y="-6.5" width="34" height="13" rx="4.5" fill="{t["accent"]}"/>'
          f'<path d="M-11 0H-5M-1 0H5M9 0H12" stroke="{t["hub"]}" stroke-width="4"/></g>')

    def stop(x, y, c):
        return f'<circle cx="{x}" cy="{y}" r="6.5" fill="{t["hub"]}" stroke="{line(c)}" stroke-width="3"/>'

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
    for x, y, r, c in ((322, 382, 10, ink), (606, 262, 16, t["accent"])):
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{t["hub"]}" stroke="{c}" stroke-width="3.5"/>'
    b += label(344, 346, "SteagnoMask", "IEEE paper, 2025", "start")
    b += f'<circle cx="606" cy="262" r="6" fill="{t["accent"]}"/>'
    b += text(634, 227, "Rupeek Fintech", 21, ink, "black") + text(634, 247, "Software developer, now", 15, t["accent"])
    x = 40
    for c, name in ((WORK, "Work"), (STUDY, "Study"), (BUILD, "Projects"), (STACK, "Stack")):
        b += f'<rect x="{x}" y="527" width="26" height="5" rx="2.5" fill="{line(c)}"/>' + text(x + 34, 535, name, 16, ink, "bold")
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
    """Four links that sit edge to edge and read as one tile."""
    items = (("portfolio", "Portfolio"), ("linkedin", "LinkedIn"), ("leetcode", "LeetCode"), ("email", "Email"))
    for i, (key, name) in enumerate(items):
        # one 848 wide tile, cut into four
        b = (f'<rect x="{.75 - i * 212}" y=".75" width="846.5" height="46.5" rx="8" fill="{t["bg"]}" stroke="{t["rule"]}" stroke-width="1.5"/>'
             + (f'<path d="M0 12V36" stroke="{t["rule"]}" stroke-width="2"/>' if i else ""))
        x = 106 - (34 + width(name, 20, "bold")) / 2
        b += f'<g transform="translate({x + 10:.1f} 24)" fill="none" stroke="{t["sub"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</g>'
        b += text(x + 34, 31, name, 20, t["ink"], "bold")
        save(f"sign-{key}-{mode}", 212, 48, name, b)


def headings(mode, t, line):
    for key, c, letter, title, note in (
            ("work", WORK, "W", "Work line", "Rupeek Fintech, Bangalore"),
            ("projects", BUILD, "P", "Projects line", "Five builds, tap a ticket to visit"),
            ("study", STUDY, "S", "Study line", "B.Tech in Computer Science, VIT Bhopal")):
        end = 70 + width(title, 28, "black") + 18
        b = f'<path d="M{end:.0f} 36H846" stroke="{t["rule"]}" stroke-width="2"/>'
        nw = width(note, 19)
        # the page behind is GitHub's own, so the note gets a plate of its own
        b += f'<rect x="{846 - nw - 58:.0f}" y="16" width="{nw + 34:.0f}" height="40" rx="8" fill="{t["bg"]}"/>' + text(846 - nw - 41, 43, note, 19, t["sub"])
        b += f'<circle cx="32" cy="36" r="21" fill="none" stroke="{line(c)}" stroke-width="3.5"/>' + text(32, 44.5, letter, 24, t["ink"], "black", "middle")
        b += text(70, 46, title, 28, t["ink"], "black")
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
    css = (".train{animation:down 18s cubic-bezier(.5,0,.5,1) infinite}"
           "@keyframes down{0%,8%{transform:none}25%,33%{transform:translateY(96px)}50%,58%{transform:translateY(192px)}75%,92%{transform:translateY(288px)}100%{transform:none}}")
    b = panel(846, 400, t["bg"]) + f'<path d="M48 0V400" stroke="{c}" stroke-width="5"/>'
    for i, (name, big, unit, how) in enumerate(stops):
        y = 56 + i * step
        if i:
            b += f'<path d="M92 {y - 48}H814" stroke="{t["rule"]}" stroke-width="1.5"/>'
        b += f'<circle cx="48" cy="{y}" r="9" fill="{t["hub"]}" stroke="{c}" stroke-width="3.5"/>'
        b += text(92, y - 2, name, 27, t["ink"], "black") + text(92, y + 26, how, 19, t["sub"])
        b += text(814, y + 2, big, 32, t["accent"] if i == 0 else t["ink"], "black", "end") + text(814, y + 26, unit, 17, t["sub"], anchor="end")
    b += f'<g class="train"><rect x="41.5" y="39" width="13" height="34" rx="4.5" fill="{t["accent"]}"/><path d="M48 45v6M48 54v6M48 63v4" stroke="{t["hub"]}" stroke-width="4"/></g>'
    save(f"work-{mode}", 846, 400, "Work at Rupeek", b, css)


# -------------------------------------------------------------------- tickets

def feature(mode, t, line):
    c = line(BUILD)
    b = panel(846, 184, t["bg"]) + f'<path d="M10 0H12V184H10Q0 184 0 174V10Q0 0 10 0Z" fill="{t["accent"]}"/>'
    b += text(36, 46, "SteagnoMask", 29, t["ink"], "black")
    b += text(36, 78, "Makes it harder for AI models to", 19, t["sub"]) + text(36, 103, "learn from a creator's work.", 19, t["sub"])
    b += f'<rect x="36" y="126" width="164" height="32" rx="16" fill="none" stroke="{t["accent"]}" stroke-width="1.5"/>' + text(118, 148, "Published in IEEE", 16, t["accent"], "bold", "middle")
    css = ".drop{animation:drop 9s cubic-bezier(.6,0,.2,1) infinite;transform-box:fill-box;transform-origin:0 50%}"
    for i, (name, before, after) in enumerate((("Image classifier accuracy", 95, 40), ("Text sentiment accuracy", 76, 50))):
        y, full = 16 + i * 80, 420
        css += f"@keyframes d{i}{{0%,10%{{transform:scaleX({before / after:.4f})}}40%,92%{{transform:none}}100%{{transform:scaleX({before / after:.4f})}}}}.d{i}{{animation-name:d{i}}}"
        b += text(394, y + 18, name, 18, t["ink"], "bold")
        b += text(814, y + 18, f"{before}% to {after}%", 20, t["ink"], "black", "end")
        b += f'<rect x="394" y="{y + 29}" width="{full}" height="20" rx="4" fill="{t["rule"]}" opacity=".6"/>'
        b += f'<rect class="drop d{i}" x="394" y="{y + 29}" width="{full * after / 100:.0f}" height="20" rx="4" fill="{c}"/>'
        x = 394 + full * before / 100
        b += f'<path d="M{x:.0f} {y + 25}V{y + 53}" stroke="{t["ink"]}" stroke-width="2.5" stroke-dasharray="5 4"/>'
        b += text(x - 6, y + 66, "without SteagnoMask", 14, t["sub"], anchor="end")
    save(f"ticket-steagnomask-{mode}", 846, 184, "SteagnoMask", b, css)


def tickets(mode, t, line):
    """Half width cards. The gap is part of the image, so two always share a row."""
    c = line(BUILD)
    for i, (key, name, desc, facts, action) in enumerate((
            ("qrbuddy", "QR Buddy", "QR tickets and attendance for events", "3 events, 500+ people each", "See it"),
            ("fridge", "Fridge Chef", "Photo of your fridge in, recipe out", "React, Vite, Gemini", "Open app"),
            ("fooddemand", "Food demand", "Team pipeline that forecasts demand", "100K+ samples, Kafka, Spark", "View code"),
            ("resq", "ResQ", "Team app for disaster response", "React Native, open source", "View code"))):
        b = f'<g transform="translate({i % 2 * 6} 0)">' + panel(417, 116, t["bg"])
        b += f'<circle cx="28" cy="31" r="6" fill="{t["hub"]}" stroke="{c}" stroke-width="3"/>' + text(46, 40, name, 25, t["ink"], "black")
        b += text(22, 71, desc, 19, t["sub"]) + text(22, 98, facts, 16, t["ink"], "bold")
        aw = width(action, 16, "bold") + 26
        b += f'<rect x="{399 - aw:.0f}" y="16" width="{aw:.0f}" height="30" rx="15" fill="none" stroke="{c}" stroke-width="1.5"/>' + text(399 - aw / 2, 36.5, action, 16, t["ink"], "bold", "middle")
        save(f"ticket-{key}-{mode}", 423, 122, name, b + "</g>")


def certificates(mode, t, line):
    """One study line, cut into three linked stops."""
    c = line(STUDY)
    for i, (key, issuer, name) in enumerate((("cloud", "Google Cloud", "Digital Leader"), ("pm", "Google", "Project Management"), ("postman", "Postman", "API Student Expert"))):
        b = f'<rect x="{-i * 282}" width="846" height="86" rx="10" fill="{t["bg"]}"/><path d="M{28 if i == 0 else 0} 22H{28 if i == 2 else 282}" stroke="{c}" stroke-width="4"/>'
        b += f'<circle cx="34" cy="22" r="7" fill="{t["hub"]}" stroke="{c}" stroke-width="3"/>'
        b += text(26, 53, name, 21, t["ink"], "black") + text(26, 74, issuer, 16, t["sub"])
        save(f"pass-{key}-{mode}", 282, 86, f"{issuer} {name}", b)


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
        b += f'<rect x="{left}" y="{y + 16}" width="26" height="18" rx="4" fill="{BRIGHT["dark"][c]}"/>'
        b += text(left + 42, y + 33, name, 23, "#fff", "bold") + text(814, y + 33, note, 19, "#b8c1d3", anchor="end")
        if i < 4:
            b += f'<path d="M{left} {y + 56}H814" stroke="#1d2330"/>'
    save("board", 846, 398, "Departures board: " + ", ".join(f"{r[2]} {r[0]}" for r in rows), b, css)


# -------------------------------------------------------------- the passengers

def train(mode, _, __):
    t, line = LIVELY[mode], BRIGHT[mode].get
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
