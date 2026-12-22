#!/usr/bin/env python3
"""
Static site builder for the Netcom Scinergy Newsantara website.
Standard library only. Usage:

    python3 build.py            # builds into ./dist
    python3 build.py --serve    # builds, then serves ./dist on http://localhost:8000

Source layout
    src/partials/*.html   shared header / footer
    src/pages/*.html      one file per page. Starts with a front-matter block:
                              ---
                              title: Page title
                              description: Meta description
                              nav: about        (which menu item is highlighted)
                              ---
    src/solutions.json    content for the 8 solution pages (generated from one template)
    src/careers.json      open positions (taken from Lowongan_V1.1.xlsx)
    assets/               css, js, images, fonts (copied as-is)

Placeholders available in pages and partials
    {{COMPANY}} {{ROOT}} {{YEAR}} {{icon:NAME}}
    {{HERO_VISUAL}} {{PHOTO_STRIP}} {{photo:FILE|ALT}} {{mosaic:F|ALT;F|ALT;F|ALT}} {{TICKER}} {{SOLUTION_EXPLORER}} {{SOLUTION_CARDS}} {{SOLUTION_OPTIONS}}
    {{PROCESS}} {{AUDIENCE}} {{NEXT_STEPS}} {{JOBS}} {{JOB_FILTERS}} {{CTA}}
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

# Single place to change the company name. Spelling follows the logo (confirmed by owner).
COMPANY = "Netcom Scinergy Newsantara"
YEAR = "2026"

BASE = Path(__file__).resolve().parent
SRC = BASE / "src"
DIST = BASE / "dist"

# Lucide-style 24x24 stroke icons (https://lucide.dev, ISC licence).
ICONS = {
    "bot": '<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2M20 14h2M15 13v2M9 13v2"/>',
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "building": '<rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
    "server": '<rect width="20" height="8" x="2" y="2" rx="2"/><rect width="20" height="8" x="2" y="14" rx="2"/><path d="M6 6h.01M6 18h.01"/>',
    "video": '<path d="m22 8-6 4 6 4V8Z"/><rect width="14" height="12" x="2" y="6" rx="2"/>',
    "code": '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
    "laptop": '<rect width="18" height="12" x="3" y="4" rx="2"/><path d="M2 20h20"/>',
    "graduation": '<path d="M22 10 12 5 2 10l10 5 10-5Z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    "arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "arrow-left": '<path d="M19 12H5M12 19l-7-7 7-7"/>',
    "arrow-up-right": '<path d="M7 17 17 7M7 7h10v10"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "close": '<path d="M18 6 6 18M6 6l12 12"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "plug": '<path d="M12 22v-5M9 8V2M15 8V2M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    "leaf": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
    "scale": '<path d="M12 3v18M7 21h10M3 7h18M6 7l-3 7a3 3 0 0 0 6 0L6 7ZM18 7l-3 7a3 3 0 0 0 6 0l-3-7Z"/>',
    "wallet": '<rect width="20" height="14" x="2" y="5" rx="2"/><path d="M2 10h20M16 15h2"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7l10-5Z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94Z"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>',
    "trending": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-10 6L2 7"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "lightbulb": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5M9 18h6M10 22h4"/>',
    "handshake": '<path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/><path d="m21 3 1 11h-2M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3M3 4h8"/>',
    "calendar": '<rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "thermometer": '<path d="M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
    "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8Z"/>',
    "pause": '<rect width="4" height="16" x="6" y="4" rx="1"/><rect width="4" height="16" x="14" y="4" rx="1"/>',
    "play": '<path d="m6 3 14 9-14 9V3Z"/>',
    "sparkles": '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "compass": '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-2.12 6.36-6.36 2.12 2.12-6.36 6.36-2.12Z"/>',
}


ICON_DIR = BASE / "assets" / "img" / "icons"


def skip_icon_masters(directory, names):
    """Keep PNGs in the build only when they are the web asset."""
    if Path(directory) != ICON_DIR:
        return []
    return [name for name in names if name.endswith(".png") and name[:-4] + ".webp" in names]


def icon_image(name):
    for ext in ("webp", "png"):
        if (ICON_DIR / f"{name}.{ext}").exists():
            return f"{name}.{ext}"
    return None
def icon(name, cls=""):
    c = f' class="{cls}"' if cls else ""
    img = icon_image(name)
    if img:
        return (f'<img class="icon-img{" " + cls if cls else ""}" src="__ROOT__assets/img/icons/{img}" alt="" '
                f'width="64" height="64" loading="lazy" decoding="async">')
    return (f'<svg{c} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{ICONS[name]}</svg>')


def esc(s):
    return html.escape(s, quote=True)


def load_json(name):
    return json.loads((SRC / name).read_text(encoding="utf-8"))


SOLUTIONS = load_json("solutions.json")
HOME = load_json("home.json")
JOBS = load_json("careers.json")

# Photos live in assets/img/photos (Unsplash License / CC0 / public domain, no people; see CREDITS.md there).
# Each solution: main photo first, then two gallery photos.
SOLUTION_PHOTOS = {
    "ai-intelligent-automation": [("ai-letters.webp", "Blue 3D letters spelling AI"),
                                  ("ai-network.webp", "Abstract network of connected nodes"),
                                  ("analytics-laptop.webp", "Laptop showing an analytics dashboard")],
    "iot-smart-monitoring": [("iot-sensor-board.webp", "Sensor module wired to a controller board"),
                             ("temp-sensor.webp", "Temperature and humidity sensor"),
                             ("pump-gauges.webp", "Pipework with pressure gauges")],
    "smart-building-systems": [("hvac-units.webp", "Rooftop HVAC units outside a modern building"),
                               ("smart-devices.webp", "Smart building hub and connected devices"),
                               ("cabling.webp", "Structured network cabling in a rack")],
    "data-center-critical-power": [("server-aisle.webp", "Server racks in a data center aisle"),
                                   ("electrical-breakers.webp", "Circuit breakers in a power distribution panel"),
                                   ("rack-cables.webp", "Network cables connected to rack equipment")],
    "modern-workplace-collaboration": [("boardroom-tv.webp", "Boardroom with a long table and wall-mounted display"),
                                       ("meeting-tv.webp", "Meeting room with a display screen"),
                                       ("meeting-white.webp", "Bright meeting room with a wall-mounted screen")],
    "custom-software-devops": [("app-design.webp", "Monitor showing mobile app designs"),
                               ("terminal.webp", "Command-line terminal on a screen"),
                               ("code-monitors.webp", "Monitors showing code on a desk")],
    "media-monitoring-public-sentiment": [("line-chart.webp", "Line chart tracking a trend over time"),
                                          ("laptop-chart.webp", "Laptop showing charts and reports"),
                                          ("ai-network.webp", "Abstract network of connected nodes")],
}


def photo(root, name, alt, cls="", eager=False):
    c = f' class="{cls}"' if cls else ""
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'<img{c} src="{root}assets/img/photos/{name}" alt="{esc(alt)}" width="1200" height="800" {loading}>'


def sol_photo(root, s, cls="", eager=False, n=0):
    name, alt = SOLUTION_PHOTOS[s["slug"]][n]
    return photo(root, name, alt, cls, eager)


def mosaic(root, items, eager=False, cls=""):
    """Three-photo collage: one large, two stacked. items = [(file, alt), ...]."""
    figs = "".join(f'<figure class="m-{i}">{photo(root, f, a, eager=eager and i == 0)}</figure>'
                   for i, (f, a) in enumerate(items[:3]))
    return f'<div class="mosaic {cls}">{figs}</div>'


NAV = [
    ("home", "Home", "index.html"),
    ("about", "About Us", "about.html"),
    ("solutions", "Solutions", "solutions.html"),
    # ("insights", "Insights", "insights.html"),  # hidden until articles are written
    ("careers", "Careers", "careers.html"),
]

# Shared stage names and order for About and the individual solutions.
ABOUT_PROCESS = [
    ("Assess", "Current systems",
     "We review your equipment and software with the people who use them and identify the problem to solve."),
    ("Design", "Project plan",
     "We specify how the systems will connect, what needs to change, and when each stage can begin."),
    ("Pilot", "Initial testing",
     "We test one process or location and compare the results with your current performance."),
    ("Roll Out", "Installation",
     "We schedule installation around your operations and test the connections between new and existing systems."),
    ("Support", "Handover",
     "We train your staff and provide documentation. Ongoing maintenance and technical support are optional."),
]

AUDIENCE_PHOTOS = ["noc-desk.webp", "plant-pipes.webp", "control-panel-temp.webp", "copier.webp", "meeting-tv-2.webp", "water-meter.webp"]

AUDIENCE = [
    ("layers", "Operations teams", "Monitor equipment across multiple sites and identify which locations need attention."),
    ("wrench", "Maintenance teams", "Use changes in temperature or vibration to investigate potential faults and schedule inspections."),
    ("building", "Building owners and facility managers", "Adjust lighting and cooling schedules to match how people use each space."),
    ("file", "Finance and administration teams", "Transfer data from invoices and forms into business applications and review flagged entries."),
    ("trending", "Workplace IT teams", "Set up meeting rooms, phone systems, and collaboration tools for employees across locations."),
    ("leaf", "Sustainability teams", "Compare energy and water use across buildings and track the impact of changes over time."),
]

TICKER = ["Generative AI Assistants", "Intelligent Document Processing", "RPA", "LoRaWAN & NB-IoT",
          "Predictive Maintenance", "Building Management Systems", "Structured Cabling", "Critical Power & UPS",
          "Precision Cooling", "DCIM", "Hybrid Meeting Rooms", "Cloud PBX", "CI/CD & DevOps",
          "AI Literacy Workshops"]


# --------------------------------------------------------------------------- components

def solution_summary(solution, page):
    if page == "solutions":
        return solution["summary"]
    if page == "home":
        return HOME["solutions"][solution["slug"]].get("short", solution["short"])
    return solution["short"]


def build_nav(active, root):
    items = []
    for key, label, href in NAV:
        if key == "solutions":
            links = "".join(
                f'<li><a href="{root}solutions/{s["slug"]}.html"><span class="mega-icon">{icon(s["icon"])}</span>'
                f'<span><strong>{esc(s["title"])}</strong><small>{esc(solution_summary(s, active))}</small></span></a></li>'
                for s in SOLUTIONS)
            cls = " is-active" if active == "solutions" else ""
            items.append(f'''<li class="has-dropdown{cls}">
<button class="nav-trigger" type="button" aria-expanded="false" aria-controls="solutions-menu">Solutions {icon("chevron")}</button>
<div class="mega" id="solutions-menu">
  <ul class="mega-list">{links}</ul>
  <div class="mega-aside">
    <p class="mega-kicker">Not sure where to start?</p>
    <p>Tell us about the problem. We’ll suggest where to begin, usually with a short pilot.</p>
    <a class="btn btn--primary btn--sm" href="{root}contact.html?solution=not-sure">Talk to Our Team {icon("arrow")}</a>
    <a class="mega-all" href="{root}solutions.html">View all solutions {icon("arrow")}</a>
  </div>
</div></li>''')
        else:
            cur = ' aria-current="page"' if key == active else ""
            items.append(f'<li><a class="nav-link" href="{root}{href}"{cur}>{label}</a></li>')
    cur = ' aria-current="page"' if active == "contact" else ""
    items.append(f'<li class="nav-cta"><a class="btn btn--primary" href="{root}contact.html"{cur}>Contact Us {icon("arrow")}</a></li>')
    return "".join(items)


def hero_visual(root):
    m = mosaic(root, [("server-room.webp", "Server cabinets in a data center"),
                      ("temp-sensor.webp", "Temperature and humidity sensor"),
                      ("iot-arduino.webp", "Microcontroller board for IoT sensors")], eager=True, cls="mosaic--hero")
    return f'''<div class="hero-media">
  {m}
  <div class="float-card float-card--top" aria-hidden="true">
    <span class="fc-icon">{icon("thermometer")}</span>
    <span><small>Server room</small><strong>Temperature within range</strong></span>
  </div>
  <div class="float-card float-card--mid" aria-hidden="true">
    <span class="fc-icon">{icon("calendar")}</span>
    <span><small>Typical start</small><strong>Short, focused pilot</strong></span>
  </div>
  <div class="float-card float-card--bottom" aria-hidden="true">
    <span class="fc-icon fc-icon--red">{icon("wrench")}</span>
    <span><small>Chiller · vibration rising</small><strong>Maintenance suggested</strong></span>
  </div>
</div>'''


def hero_solutions(root):
    items = "".join(
        f'<li><a class="hs-card" href="{root}solutions/{s["slug"]}.html">'
        f'<span class="hs-top"><span class="hs-icon">{icon(s["icon"])}</span><span class="hs-num">{i:02d}</span></span>'
        f'<h3>{esc(s["title"])}</h3><p>{esc(s["short"])}</p>'
        f'<span class="hs-more">Learn more {icon("arrow")}</span></a></li>'
        for i, s in enumerate(SOLUTIONS, 1))
    return f'''<div class="hero-solutions">
  <div class="hs-head">
    <p class="hs-title"><span class="hs-count">{len(SOLUTIONS)}</span><span>Solution Areas, One Partner<small>From AI and IoT to data centers, workplaces and IT devices.</small></span></p>
    <a class="text-link text-link--light" href="{root}solutions.html">View all solutions {icon("arrow")}</a>
  </div>
  <ul class="hs-list">{items}</ul>
</div>'''
def photo_strip(root):
    items = [("server-rows.webp", "Rows of server cabinets", "Data centers"),
             ("scada-chiller.webp", "Control room screens monitoring a chiller plant", "Smart buildings"),
             ("plant-pipes.webp", "Pipework and valves in a plant room", "Industrial sites"),
             ("boardroom-tv.webp", "Boardroom with a wall-mounted display", "Meeting rooms"),
             ("electrical-panel.webp", "Wired terminals in an electrical panel", "Energy & utilities")]
    figs = "".join(f'<figure class="strip-item reveal">{photo(root, f, a)}<figcaption>{esc(c)}</figcaption></figure>'
                   for f, a, c in items)
    return f'<div class="photo-strip">{figs}</div>'


def ticker():
    items = "".join(f"<li>{esc(t)}</li>" for t in TICKER)
    return f'''<section class="ticker" aria-label="Technologies we work with">
  <div class="ticker-track">
    <ul class="ticker-list">{items}</ul>
    <ul class="ticker-list" aria-hidden="true">{items}</ul>
  </div>
  <button class="ticker-toggle" type="button" aria-pressed="false" aria-label="Pause scrolling list">
    <span class="i-pause">{icon("pause")}</span><span class="i-play">{icon("play")}</span>
  </button>
</section>'''


def solution_explorer(root):
    tabs, panels = [], []
    for i, s in enumerate(SOLUTIONS):
        sel = "true" if i == 0 else "false"
        tabs.append(
            f'<button class="ex-tab" role="tab" id="ex-tab-{i}" aria-controls="ex-panel-{i}" aria-selected="{sel}" '
            f'tabindex="{0 if i == 0 else -1}"><span class="ex-num">{i + 1:02d}</span>{icon(s["icon"])}<span>{esc(s["title"])}</span></button>')
        offers = "".join(f"<li>{esc(n)}</li>" for n, _ in s["offers"][:5])
        chips = "".join(f"<li>{esc(o)}</li>" for o in s["outcomes"])
        chips_html = (f'<p class="ex-sub">{esc(s["outcomesTitle"])}</p><ul class="chips">{chips}</ul>' if chips else "")
        panels.append(f'''<div class="ex-panel" role="tabpanel" id="ex-panel-{i}" aria-labelledby="ex-tab-{i}" tabindex="0">
  <figure class="ex-photo">{sol_photo(root, s)}</figure>
  <div class="ex-body">
  <div class="ex-panel-head">
    <span class="ex-icon">{icon(s["icon"])}</span>
    <p class="ex-kicker">{esc(s["title"])}</p>
  </div>
  <h3>{esc(s["headline"])}</h3>
  <p class="ex-intro">{esc(s["intro"])}</p>
  <div class="ex-cols">
    <div><p class="ex-sub">What we offer</p><ul class="tick-list">{offers}</ul></div>
    <div>{chips_html}</div>
  </div>
  <a class="btn btn--primary" href="{root}solutions/{s["slug"]}.html">Explore {esc(s["title"])} {icon("arrow")}</a>
  </div>
</div>''')
    return f'''<div class="explorer">
  <div class="ex-tabs" role="tablist" aria-label="Solutions" aria-orientation="vertical">{"".join(tabs)}</div>
  <div class="ex-panels">{"".join(panels)}</div>
</div>'''


def solution_cards(root):
    out = []
    for i, s in enumerate(SOLUTIONS):
        out.append(
            f'<a class="sol-card reveal" href="{root}solutions/{s["slug"]}.html">'
            f'<span class="sol-media">{sol_photo(root, s)}<span class="sol-icon">{icon(s["icon"])}</span></span>'
            f'<span class="sol-body"><span class="sol-num">{i + 1:02d}</span>'
            f'<h3>{esc(s["title"])}</h3><p>{esc(s["summary"])}</p>'
            f'<span class="sol-more">{len(s["offers"])} services {icon("arrow-up-right")}</span></span></a>')
    return '<div class="sol-grid">' + "".join(out) + "</div>"


def solution_options():
    opts = ['<option value="">Select a solution</option>']
    opts += [f'<option value="{s["slug"]}">{esc(s["title"])}</option>' for s in SOLUTIONS]
    opts.append('<option value="not-sure">Not sure yet</option>')
    return "".join(opts)


def process_html(stages=ABOUT_PROCESS):
    steps = "".join(
        f'''<li class="tl-step reveal"><span class="tl-dot" aria-hidden="true">{i + 1:02d}</span>
<p class="tl-meta">{esc(meta)}</p><h3>{esc(title)}</h3><p>{esc(text)}</p></li>'''
        for i, (title, meta, text) in enumerate(stages))
    return f'<ol class="timeline">{steps}</ol>'


def audience_html():
    items = "".join(
        f'<li class="aud reveal"><figure class="aud-photo">{photo("{{ROOT}}", AUDIENCE_PHOTOS[i], "")}</figure>'
        f'<div class="aud-text"><span class="aud-icon">{icon(ic)}</span><strong>{esc(t)}</strong> <span>{esc(d)}</span></div></li>'
        for i, (ic, t, d) in enumerate(AUDIENCE))
    return f'<ul class="aud-grid">{items}</ul>'


def next_steps():
    return f'''<ol class="next-steps">
  <li><span class="ns-icon">{icon("mail")}</span><div><strong>Initial response</strong><span>Our solutions team will reply within one business day.</span></div></li>
  <li><span class="ns-icon">{icon("compass")}</span><div><strong>Free discovery session</strong><span>We’ll discuss your current setup and agree on what the project should achieve.</span></div></li>
  <li><span class="ns-icon">{icon("calendar")}</span><div><strong>Project outline</strong><span>You’ll receive an outline of the work, how long it could take, and what it could cost.</span></div></li>
</ol>'''


def consultation_steps():
    return f'''<ol class="next-steps">
  <li><span class="ns-icon">{icon("mail")}</span><div><strong>Initial response</strong><span>Our team reviews your request and follows up with any questions.</span></div></li>
  <li><span class="ns-icon">{icon("compass")}</span><div><strong>Consultation</strong><span>We discuss your goals, current systems, and technical requirements.</span></div></li>
  <li><span class="ns-icon">{icon("calendar")}</span><div><strong>Project outline</strong><span>We recommend an approach and outline the scope of work and expected timeline.</span></div></li>
</ol>'''


def job_filters():
    levels = []
    for j in JOBS:
        if j["level"] not in levels:
            levels.append(j["level"])
    btns = [f'<button type="button" class="chip-btn" aria-pressed="true" data-filter="all">All <span>{len(JOBS)}</span></button>']
    for lv in levels:
        n = sum(1 for j in JOBS if j["level"] == lv)
        btns.append(f'<button type="button" class="chip-btn" aria-pressed="false" data-filter="{esc(lv.lower())}">{esc(lv)} <span>{n}</span></button>')
    return f'<div class="filter-bar" role="group" aria-label="Filter positions by level" data-filter-target="#job-list">{"".join(btns)}</div>'


def jobs_html(root):
    out = []
    for j in JOBS:
        req = "".join(f"<li>{esc(x)}</li>" for x in j["requirements"])
        res = "".join(f"<li>{esc(x)}</li>" for x in j["responsibilities"])
        out.append(f'''<details class="job reveal" data-cat="{esc(j["level"].lower())}">
  <summary>
    <span class="job-level">{esc(j["level"])}</span>
    <span class="job-title">{esc(j["title"])}</span>
    <span class="job-open">Role details {icon("chevron", "chev")}</span>
  </summary>
  <div class="job-body">
    <div><h4>Responsibilities</h4><ul>{res}</ul></div>
    <div><h4>Requirements</h4><ul>{req}</ul></div>
    <div class="job-apply"><a class="btn btn--primary" href="{root}contact.html?position={esc(j["title"])}">Apply for This Role {icon("arrow")}</a></div>
  </div>
</details>''')
    return f'<div id="job-list">{"".join(out)}</div>'


def cta(root, solution=None):
    query = f'?solution={esc(solution["slug"])}' if solution else ""
    prompt = solution["consultation"] if solution else "Tell us about your current systems and what you want to improve."
    return f'''<section class="section section--tight"><div class="container">
  <div class="cta reveal">
    <div class="cta-copy">
      <p class="eyebrow eyebrow--light">Project planning</p>
      <h2>Your First Consultation</h2>
      <p>{esc(prompt)}</p>
      <div class="btn-row"><a class="btn btn--primary btn--lg" href="{root}contact.html{query}#faq">Read the FAQ {icon("arrow")}</a></div>
    </div>
    <div class="cta-steps">{consultation_steps()}</div>
  </div>
</div></section>'''


# ---------- Home page (corporate layout, styled by assets/css/home.css) ----------
def h_sol_icon(root, s):
    extra = " h-sol-icon--img" if icon_image(s["icon"]) else ""
    return f'<span class="h-sol-icon{extra}">{icon(s["icon"])}</span>'
def h_solutions(root):
    out = []
    for i, s in enumerate(SOLUTIONS, 1):
        name, alt = SOLUTION_PHOTOS[s["slug"]][0]
        copy = HOME["solutions"][s["slug"]]
        out.append(
            f'<details class="h-sol" name="h-sol">'
            f'<summary><span class="h-sol-num">{i:02d}</span>{h_sol_icon(root, s)}'
            f'<h3>{esc(s["title"])}</h3><span class="h-sol-short">{esc(solution_summary(s, "home"))}</span>'
            f'<span class="h-sol-toggle" aria-hidden="true">{icon("plus")}</span></summary>'
            f'<div class="h-sol-body"><figure class="h-sol-photo">{photo(root, name, alt)}</figure>'
            f'<div class="h-sol-copy"><h4>{esc(copy["headline"])}</h4><p>{esc(copy["intro"])}</p>'
            f'<a class="btn btn--primary" href="{root}solutions/{s["slug"]}.html">Explore {esc(s["title"])} {icon("arrow")}</a>'
            f'</div></div></details>')
    return f'<div class="h-sols">{"".join(out)}</div>'
def h_process():
    steps = "".join(
        f'<li class="reveal"><span class="h-step-num">{i:02d}</span><p class="h-step-meta">{esc(meta)}</p>'
        f'<h3>{esc(title)}</h3><p>{esc(text)}</p></li>'
        for i, (title, meta, text) in enumerate(HOME["process"], 1))
    return f'<ol class="h-steps">{steps}</ol>'
def h_examples(root):
    rows = "".join(
        f'<li class="reveal"><figure>{photo(root, image, "")}</figure>'
        f'<div class="h-aud-text"><span class="h-aud-icon">{icon(ic)}</span><h3>{esc(title)}</h3><p>{esc(text)}</p></div></li>'
        for ic, image, title, text in HOME["examples"])
    return f'<ul class="h-aud">{rows}</ul>'


def render(text, root):
    reps = {
        "{{SOLUTION_EXPLORER}}": lambda: solution_explorer(root),
        "{{SOLUTION_CARDS}}": lambda: solution_cards(root),
        "{{SOLUTION_OPTIONS}}": solution_options,
        "{{HERO_VISUAL}}": lambda: hero_visual(root),
        "{{PHOTO_STRIP}}": lambda: photo_strip(root),
        "{{HERO_SOLUTIONS}}": lambda: hero_solutions(root),
        "{{TICKER}}": ticker,
        "{{PROCESS}}": process_html,
        "{{ABOUT_PROCESS}}": process_html,
        "{{AUDIENCE}}": audience_html,
        "{{NEXT_STEPS}}": next_steps,
        "{{CONSULTATION_STEPS}}": consultation_steps,
        "{{JOB_FILTERS}}": job_filters,
        "{{JOBS}}": lambda: jobs_html(root),
        "{{CTA}}": lambda: cta(root),
        "{{H_SOLUTIONS}}": lambda: h_solutions(root),
        "{{H_PROCESS}}": h_process,
        "{{H_EXAMPLES}}": lambda: h_examples(root),
    }
    for k, fn in reps.items():
        if k in text:
            text = text.replace(k, fn())
    text = re.sub(r"\{\{icon:([a-z-]+)\}\}", lambda m: icon(m.group(1)), text)
    text = re.sub(r"\{\{mosaic:([^}]+)\}\}", lambda m: mosaic(root, [tuple(x.split("|", 1)) for x in m.group(1).split(";")], eager=True), text)
    text = re.sub(r"\{\{photo:([\w.-]+)\|([^}]*)\}\}", lambda m: photo(root, m.group(1), m.group(2)), text)
    return text.replace("{{COMPANY}}", COMPANY).replace("{{ROOT}}", root).replace("{{YEAR}}", YEAR)


# Headings use title case: capitalize every word except articles, conjunctions and short prepositions.
MINOR_WORDS = {"a", "an", "the", "and", "but", "or", "nor", "for", "so", "yet", "as", "at", "by",
               "in", "of", "on", "to", "up", "via", "vs.", "per", "with"}
def keep_hyphenated_words(html_text):
    """Put a word joiner after each hyphen in words like "hands-on" inside paragraphs and
    list items, so a line never ends with a dangling hyphen."""
    def fix_block(m):
        inner = re.sub(r"(^|>)([^<]+)", lambda t: t.group(1) + re.sub(
            r"(?<![\w/.-])(\w+(?:-\w+)+)(?![\w/.-])", lambda w: w.group(1).replace("-", "-\u2060"), t.group(2)), m.group(2))
        return f"<{m.group(1)}{inner}</{m.group(3)}>"
    return re.sub(r"<((?:p|li|h[1-4])(?:\s[^>]*)?>)([\s\S]*?)</(p|li|h[1-4])>", fix_block, html_text)
def title_case_headings(html_text):
    def fix(m):
        parts = re.split(r"(<[^>]+>)", m.group(2))
        # Positions of every word across text parts, so first/last word rules span inline tags.
        words = [(pi, wi) for pi, p in enumerate(parts) if not p.startswith("<")
                 for wi, w in enumerate(p.split(" ")) if w]
        split = {pi: p.split(" ") for pi, p in enumerate(parts) if not p.startswith("<")}
        start = True
        for n, (pi, wi) in enumerate(words):
            w = split[pi][wi]
            if w.lower() in MINOR_WORDS and not start and n != len(words) - 1:
                w = w.lower()
            else:
                w = "-".join(x[:1].upper() + x[1:] if (j == 0 or x.lower() not in MINOR_WORDS) else x
                             for j, x in enumerate(w.split("-")))
            split[pi][wi] = w
            start = w[-1] in ":.?!"
        for pi, ws in split.items():
            parts[pi] = " ".join(ws)
        return f"<{m.group(1)}{''.join(parts)}</{m.group(3)}>"
    return re.sub(r"<(h[1-4][^>]*>)([\s\S]*?)</(h[1-4])>", fix, html_text)
def layout(title, description, nav, body, root, solution_slug=None):
    header = (SRC / "partials" / "header.html").read_text(encoding="utf-8")
    footer = (SRC / "partials" / "footer.html").read_text(encoding="utf-8")
    footer_cta = "" if nav == "home" else (SRC / "partials" / "footer-cta.html").read_text(encoding="utf-8")
    footer = footer.replace("{{FOOTER_CTA}}\n", footer_cta)
    footer = footer.replace("{{CONSULTATION_LABEL}}", "Request a Consultation" if nav in ("about", "solutions") else "Book a Consultation")
    footer = footer.replace("{{SOLUTION_QUERY}}", f"?solution={esc(solution_slug)}" if solution_slug else "")
    footer_solutions = "".join(
        f'<li><a href="{root}solutions/{s["slug"]}.html">{esc(s["title"])}</a></li>' for s in SOLUTIONS)
    header = header.replace("{{NAV}}", build_nav(nav, root))
    footer = footer.replace("{{FOOTER_SOLUTIONS}}", footer_solutions)
    full_title = render(f"{title} | {COMPANY}" if title != COMPANY else COMPANY, root)
    desc = render(description, root)
    home_css = f'<link rel="stylesheet" href="{root}assets/css/home.css">\n' if nav == "home" else ""
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#162e54">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<link rel="icon" href="{root}assets/img/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/inter-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/sora-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/css/style.css">
{home_css}<link rel="stylesheet" href="{root}assets/css/corp.css">
</head>
<body data-page="{esc(nav)}">
{header}
<main id="main">
{body}
</main>
{footer}
<script src="{root}assets/js/main.js" defer></script>
</body>
</html>
'''
    return render(page, root)


def parse_page(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if not m:
        raise SystemExit(f"{path.name}: missing front matter")
    meta = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)}
    return meta, raw[m.end():]


def solution_page(s, root):
    idx = SOLUTIONS.index(s)
    prev_s = SOLUTIONS[idx - 1]
    next_s = SOLUTIONS[(idx + 1) % len(SOLUTIONS)]
    offers = "".join(
        f'<li class="offer reveal"><span class="offer-num">{i + 1:02d}</span><div><h3>{esc(n)}</h3><p>{esc(d)}</p></div></li>'
        for i, (n, d) in enumerate(s["offers"]))
    current = ' aria-current="page"'
    side = "".join(
        f'<li><a href="{root}solutions/{o["slug"]}.html"{current if o is s else ""}>{icon(o["icon"])}<span>{esc(o["title"])}</span></a></li>'
        for o in SOLUTIONS)
    outcomes = ""
    if s["outcomes"]:
        tiles = "".join(f'<li class="reveal"><span>{icon("check")}</span>{esc(o)}</li>' for o in s["outcomes"])
        outcomes = f'''<section class="sol-block" id="outcomes" aria-labelledby="outcomes-h">
      <p class="eyebrow">{esc(s["outcomesTitle"])}</p>
      <h2 id="outcomes-h">{"What You Can Expect" if s["outcomesTitle"] == "Typical Outcomes" else "Ways to Work Together"}</h2>
      <ul class="outcome-grid">{tiles}</ul>
    </section>'''
    facts = "".join(
        f'<div class="glance-row"><span>{esc(label)}</span><strong>{esc(value)}</strong></div>'
        for label, value in s["facts"])
    stages = [(title, "Implementation" if title == "Roll Out" else label, s["stages"][title])
              for title, label, _ in ABOUT_PROCESS]
    glance_outcomes = "".join(f"<li>{esc(o)}</li>" for o in s["outcomes"][:3])
    glance_extra = (f'<div class="glance-row glance-row--list"><span>{esc(s["outcomesTitle"])}</span><ul>{glance_outcomes}</ul></div>'
                    if glance_outcomes else "")
    return f'''<section class="page-hero">
  <div class="container page-hero-grid">
    <div>
      <nav class="breadcrumb" aria-label="Breadcrumb"><ol>
        <li><a href="{root}index.html">Home</a></li><li><a href="{root}solutions.html">Solutions</a></li><li aria-current="page">{esc(s["title"])}</li>
      </ol></nav>
      <p class="eyebrow eyebrow--light"><span class="eyebrow-icon">{icon(s["icon"])}</span>{esc(s["title"])}</p>
      <h1>{esc(s["headline"])}</h1>
      <p class="lead">{esc(s["intro"])}</p>
      <div class="btn-row">
        <a class="btn btn--primary btn--lg" href="{root}contact.html?solution={s["slug"]}">Request a Consultation {icon("arrow")}</a>
        <a class="btn btn--ghost btn--lg" href="#offer">Explore Services</a>
      </div>
    </div>
    <div class="hero-media hero-media--page">
    <figure class="hero-photo">{sol_photo(root, s, eager=True)}</figure>
    <aside class="glance" aria-label="At a glance">
      <p class="glance-title">At a glance</p>
      <div class="glance-row"><span>Services</span><strong>{len(s["offers"])}</strong></div>
      {facts}
      {glance_extra}
    </aside>
    </div>
  </div>
</section>

<section class="section">
  <div class="container sol-layout">
    <aside class="sol-side" aria-label="All solutions">
      <p class="sol-side-title">All solutions</p>
      <ul>{side}</ul>
    </aside>
    <div class="sol-main">
      <section class="sol-block" id="offer" aria-labelledby="offer-h">
        <p class="eyebrow">{esc(s["title"])}</p>
        <h2 id="offer-h">What We Offer</h2>
        <ol class="offer-list">{offers}</ol>
      </section>
      <div class="sol-gallery">
        <figure>{sol_photo(root, s, n=1)}</figure>
        <figure>{sol_photo(root, s, n=2)}</figure>
      </div>
      {outcomes}
      <section class="sol-block" aria-labelledby="deliver-h">
        <p class="eyebrow">How we work</p>
        <h2 id="deliver-h">Project Stages</h2>
        {process_html(stages)}
      </section>
      <nav class="pager" aria-label="More solutions">
        <a href="{root}solutions/{prev_s["slug"]}.html" rel="prev">{icon("arrow-left")}<span><small>Previous</small>{esc(prev_s["title"])}</span></a>
        <a href="{root}solutions/{next_s["slug"]}.html" rel="next" class="pager-next"><span><small>Next</small>{esc(next_s["title"])}</span>{icon("arrow")}</a>
      </nav>
    </div>
  </div>
</section>
{cta(root, s)}'''


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(BASE / "assets", DIST / "assets", ignore=skip_icon_masters)

    count = 0
    for path in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse_page(path)
        if meta.get("hidden") == "true":
            continue
        out = keep_hyphenated_words(title_case_headings(layout(meta["title"], meta["description"], meta.get("nav", ""), render(body, ""), ""))).replace("__ROOT__", "")
        (DIST / path.name).write_text(out, encoding="utf-8")
        count += 1

    (DIST / "solutions").mkdir()
    for s in SOLUTIONS:
        out = keep_hyphenated_words(title_case_headings(layout(s["title"], s["intro"], "solutions", solution_page(s, "../"), "../", solution_slug=s["slug"]))).replace("__ROOT__", "../")
        (DIST / "solutions" / f'{s["slug"]}.html').write_text(out, encoding="utf-8")
        count += 1

    leftovers = [p for p in DIST.rglob("*.html") if "{{" in p.read_text(encoding="utf-8")]
    if leftovers:
        raise SystemExit(f"Unreplaced placeholders in: {', '.join(str(p) for p in leftovers)}")
    print(f"Built {count} pages into {DIST}")

    if "--serve" in sys.argv:
        import functools
        import http.server
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))
        print("Serving on http://localhost:8000 (Ctrl+C to stop)")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()


if __name__ == "__main__":
    main()
