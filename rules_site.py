#!/usr/bin/env python3
"""Render the static rules site into rules-site/ from rules_read.py data and the markdown.

Plain Python, stdlib only. One command rebuilds the whole site:

  python rules_site.py                 # write rules-site/ next to this script
  python rules_site.py --out DIR
  python rules_site.py --projects FILE

Pages:
  index.html            fleet home: every project, totals, links
  <project>.html        one page per project: stats, current card, cards, rules text
  rules.html            PROJECT-RULES.md and every project's rules/RULES.md
  style.css             shared style
"""

import argparse
import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rules_read  # noqa: E402

CSS = """
:root{--bg:#0a0b0d;--panel:#111318;--panel2:#151820;--line:#22262e;--text:#e9ebef;--mute:#8b929d;
--accent:#ff7a45;--accent2:#ffd166;--ok:#5ad19a;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);
font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1120px;margin:0 auto;padding:0 28px}
header.top{border-bottom:1px solid var(--line);padding:20px 0}
header.top .wrap{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.brand{font-family:var(--mono);font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
nav a{font-family:var(--mono);font-size:13px;margin-left:18px;color:var(--text)}
nav a:hover{color:var(--accent)}
.hero{padding:84px 0 56px;border-bottom:1px solid var(--line);
background:radial-gradient(900px 420px at 15% -10%,rgba(255,122,69,.16),transparent 60%)}
.kicker{font-family:var(--mono);font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin-bottom:18px}
h1{font-size:clamp(2.4rem,6vw,4.7rem);line-height:1.02;letter-spacing:-.03em;margin:0 0 22px;font-weight:760}
h1 em{font-style:italic;color:var(--accent);font-weight:520}
.lede{max-width:680px;font-size:1.15rem;color:#c3c8d1;margin:0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1px;background:var(--line);
border:1px solid var(--line);border-radius:14px;overflow:hidden;margin:44px 0 0}
.stat{background:var(--panel);padding:22px 24px}
.stat b{display:block;font-size:2.1rem;line-height:1;letter-spacing:-.02em;font-weight:720}
.stat span{display:block;margin-top:8px;font-family:var(--mono);font-size:11px;letter-spacing:.12em;
text-transform:uppercase;color:var(--mute)}
section{padding:64px 0;border-bottom:1px solid var(--line)}
.secno{font-family:var(--mono);font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);margin-bottom:12px}
.secno b{color:var(--accent);font-weight:500}
h2{font-size:clamp(1.7rem,3.6vw,2.6rem);line-height:1.1;letter-spacing:-.02em;margin:0 0 14px;font-weight:720}
h3{font-size:1.15rem;margin:0 0 8px;letter-spacing:-.01em}
p.sub{color:#b8bec8;max-width:720px;margin:0 0 30px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:18px}
.grid.two{grid-template-columns:repeat(auto-fill,minmax(440px,1fr))}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:24px;position:relative;transition:border-color .15s,transform .15s}
.card:hover{border-color:#39404c;transform:translateY(-1px)}
.card.current{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent) inset,0 18px 50px -24px rgba(255,122,69,.5);
background:linear-gradient(180deg,rgba(255,122,69,.08),var(--panel) 55%)}
.card.landed{opacity:.86}
.card .id{font-family:var(--mono);font-size:12px;letter-spacing:.08em;color:var(--mute)}
.card.current .id{color:var(--accent)}
.card .pill{position:absolute;top:20px;right:20px;font-family:var(--mono);font-size:10px;letter-spacing:.12em;
text-transform:uppercase;padding:4px 9px;border-radius:999px;border:1px solid var(--line);color:var(--mute)}
.pill.current{color:#0a0b0d;background:var(--accent);border-color:var(--accent)}
.pill.landed{color:var(--ok);border-color:rgba(90,209,154,.4)}
.pill.open{color:var(--mute)}
.card h3{margin-top:10px}
.card .meta{margin-top:14px;font-family:var(--mono);font-size:12px;color:var(--mute);line-height:1.7;word-break:break-word}
.card .meta b{color:#aab1bc;font-weight:500}
.card .goal{color:#aab1bc;margin:10px 0 0}
.progress{height:6px;background:var(--panel2);border-radius:999px;margin-top:18px;overflow:hidden}
.progress i{display:block;height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2))}
.steps{margin:14px 0 0;padding:0;list-style:none;font-size:.93rem;color:#c3c8d1}
.steps li{padding-left:24px;position:relative;margin:6px 0}
.steps li:before{content:"";position:absolute;left:0;top:5px;width:12px;height:12px;border-radius:3px;border:1px solid #3a414d}
.steps li.done:before{background:var(--ok);border-color:var(--ok)}
.steps li.done{color:var(--mute);text-decoration:line-through}
.steps li.next:before{border-color:var(--accent)}
.steps li.next{color:#fff}
.btn{display:inline-block;font-family:var(--mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;
border:1px solid var(--line);border-radius:999px;padding:9px 16px;margin-top:20px;color:var(--text)}
.btn:hover{border-color:var(--accent);color:var(--accent);text-decoration:none}
.btn.solid{background:var(--accent);border-color:var(--accent);color:#0a0b0d}
.btn.solid:hover{background:var(--accent2);border-color:var(--accent2);color:#0a0b0d}
table{width:100%;border-collapse:collapse;font-size:.95rem}
th,td{text-align:left;padding:12px 14px;border-bottom:1px solid var(--line)}
th{font-family:var(--mono);font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--mute);font-weight:500}
td.num{font-family:var(--mono)}
.doc{max-width:820px}
.doc h1{font-size:2.1rem;margin:0 0 20px}
.doc h2{font-size:1.45rem;margin:38px 0 12px}
.doc h3{font-size:1.1rem;margin:26px 0 8px;color:#dfe3ea}
.doc p,.doc li{color:#c3c8d1}
.doc ul,.doc ol{padding-left:22px}
.doc li{margin:6px 0}
.doc code{font-family:var(--mono);font-size:.86em;background:var(--panel2);border:1px solid var(--line);padding:1px 5px;border-radius:5px;color:#ffd9c7}
.doc pre{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px 18px;overflow:auto}
.doc pre code{background:none;border:0;padding:0;color:#d6dae1}
.doc blockquote{border-left:2px solid var(--accent);margin:14px 0;padding:2px 0 2px 16px;color:var(--mute)}
footer{padding:44px 0 64px;color:var(--mute);font-family:var(--mono);font-size:12px}
.crumb{font-family:var(--mono);font-size:12px;color:var(--mute);margin-bottom:18px}
.crumb a{color:var(--mute)}
.crumb a:hover{color:var(--accent)}
@media(max-width:640px){.hero{padding:56px 0 40px}section{padding:48px 0}.grid.two{grid-template-columns:1fr}}
"""


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return s or "project"


def fmt_num(value):
    if isinstance(value, float) and value == int(value):
        value = int(value)
    return str(value)


def fmt_pct(done, total):
    try:
        p = 0 if not total else max(0, min(100, int(round(100.0 * done / total))))
    except Exception:
        p = 0
    return p


def inline(text):
    out = esc(text)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', out)
    return out


def md_to_html(text):
    """Small markdown reader: headings, lists, code blocks, rules, paragraphs."""
    lines = str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    in_code = False
    code_buf = []
    list_tag = None
    para = []

    def flush_para():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    def close_list():
        nonlocal list_tag
        if list_tag:
            out.append("</%s>" % list_tag)
            list_tag = None

    for line in lines:
        if line.strip().startswith("```"):
            flush_para()
            close_list()
            if in_code:
                out.append("<pre><code>" + esc("\n".join(code_buf)) + "</code></pre>")
                code_buf = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_buf.append(line)
            continue
        stripped = line.strip()
        if not stripped:
            flush_para()
            close_list()
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            flush_para()
            close_list()
            lvl = min(len(m.group(1)) + 0, 4)
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
            continue
        if re.match(r"^(-{3,}|\*{3,})$", stripped):
            flush_para()
            close_list()
            out.append("<hr>")
            continue
        m = re.match(r"^[-*]\s+(.*)$", stripped)
        if m:
            flush_para()
            if list_tag != "ul":
                close_list()
                list_tag = "ul"
                out.append("<ul>")
            out.append("<li>" + inline(m.group(1)) + "</li>")
            continue
        m = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if m:
            flush_para()
            if list_tag != "ol":
                close_list()
                list_tag = "ol"
                out.append("<ol>")
            out.append("<li>" + inline(m.group(1)) + "</li>")
            continue
        m = re.match(r"^>\s?(.*)$", stripped)
        if m:
            flush_para()
            close_list()
            out.append("<blockquote>" + inline(m.group(1)) + "</blockquote>")
            continue
        flush_para()
        close_list()
        para.append(stripped)
    if in_code:
        out.append("<pre><code>" + esc("\n".join(code_buf)) + "</code></pre>")
    flush_para()
    close_list()
    return "\n".join(out)


def page(title, body, active="home"):
    nav = [
        ('index.html', 'Fleet', 'home'),
        ('rules.html', 'Rules', 'rules'),
    ]
    links = "".join(
        '<a href="%s"%s>%s</a>' % (href, ' style="color:var(--accent)"' if key == active else '', label)
        for href, label, key in nav)
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top"><div class="wrap">
<span class="brand">buffy fleet &middot; rules</span>
<nav>%s</nav>
</div></header>
%s
<footer><div class="wrap">Built by rules_site.py from each project's rules/ folder. Do not edit rules-site/ by hand.</div></footer>
</body>
</html>
""" % (esc(title), links, body)


def card_html(card):
    state = card.get("state") or "open"
    pill = {"landed": "landed", "current": "current card", "open": "open"}.get(state, state)
    return """<article class="card %s" id="card-%s">
<span class="pill %s">%s</span>
<div class="id">%s</div>
<h3>%s</h3>
%s%s
<div class="meta"><b>files:</b> %s<br><b>done when:</b> %s</div>
</article>""" % (
        esc(state), esc(card.get("id")), esc(state), esc(pill),
        esc(card.get("id")), esc(card.get("title")),
        ('<p class="goal">' + esc(card["goal"]) + '</p>') if card.get("goal") else "",
        "",
        esc(card.get("files") or "-"), esc(card.get("done_when") or "-"),
    )


def project_page(p, all_projects):
    cards = p.get("cards") or []
    landed = [c for c in cards if c.get("state") == "landed"]
    opened = [c for c in cards if c.get("state") != "landed"]
    cur = p.get("current_card")
    cur_card = next((c for c in cards if c.get("state") == "current"), None)
    if cur_card is not None:
        cur_card = dict(cur_card)
        cur_card["goal"] = ""

    stats = """<div class="stats">
<div class="stat"><b>%s / %s</b><span>cards landed</span></div>
<div class="stat"><b>%s / %s h</b><span>hours done</span></div>
<div class="stat"><b>%d</b><span>cards open</span></div>
<div class="stat"><b>%s</b><span>current card</span></div>
</div>""" % (
        p["cards_done"], p["cards_total"], fmt_num(p["hours_done"]), fmt_num(p["hours_total"]),
        p["cards_open"], esc(p["current_card_id"] or "-"))

    hero = """<div class="hero"><div class="wrap">
<div class="crumb"><a href="index.html">&larr; all projects</a> &middot; %s</div>
<div class="kicker">%s</div>
<h1>%s</h1>
<p class="lede">%s</p>
%s
</div></div>""" % (
        esc(p["name"]), "Roadmap &middot; %s" % esc(p["name"]), esc(p["name"]),
        esc(p.get("goal") or "No goal line in rules/ROADMAP.md yet."), stats)

    parts = [hero]

    if cur is not None:
        steps = p.get("steps") or []
        step_html = "".join(
            '<li class="%s">%s</li>' % (
                "done" if s["done"] else ("next" if s["text"] == cur.get("top_step") and not any(
                    (not t["done"]) for t in steps[:i]) else ""),
                esc(s["text"]))
            for i, s in enumerate(steps))
        step_html = step_html.replace('<li class="">', '<li>')
        parts.append("""<section id="now"><div class="wrap">
<div class="secno"><b>01</b> &mdash; Now</div>
<h2>%s &middot; %s</h2>
<p class="sub">%s</p>
<div class="card current">
<span class="pill current">current card</span>
<div class="id">%s</div>
<h3>%s</h3>
%s
<ul class="steps">%s</ul>
<div class="meta"><b>files:</b> %s<br><b>done when:</b> %s</div>
<div class="progress"><i style="width:%d%%"></i></div>
<div class="meta" style="margin-top:10px">steps %d / %d done%s</div>
</div>
</div></section>""" % (
            esc(p["name"]), esc(cur["id"]),
            esc(("Top unchecked step: " + cur["top_step"]) if cur.get("top_step") else "No unchecked step left in rules/TASKS.md."),
            esc(cur["id"]), esc(cur["title"]),
            ('<p class="goal">Read <code>rules/RULES.md</code> and <code>rules/TASKS.md</code> first.</p>' if cur["id"] else ""),
            step_html or "<li>No steps in rules/TASKS.md.</li>",
            esc(cur.get("files") or "-"), esc(cur.get("done_when") or "-"),
            fmt_pct(cur.get("steps_done", 0), cur.get("steps_total", 0)),
            cur.get("steps_done", 0), cur.get("steps_total", 0),
            "" if cur["id"] else " (no current card id)",
        ))

    if opened:
        n = "02" if cur is not None else "01"
        parts.append("""<section id="open"><div class="wrap">
<div class="secno"><b>%s</b> &mdash; Open cards</div>
<h2>%d card%s still open.</h2>
<p class="sub">One card at a time. The highlighted card is the one in rules/TASKS.md now.</p>
<div class="grid">%s</div>
</div></section>""" % (n, len(opened), "" if len(opened) == 1 else "s",
                       "".join(card_html(c) for c in opened)))

    n = "%02d" % (3 if (cur is not None and opened) else (2 if (cur is not None or opened) else 1))
    if landed:
        parts.append("""<section id="landed"><div class="wrap">
<div class="secno"><b>%s</b> &mdash; Landed cards</div>
<h2>%d card%s landed.</h2>
<p class="sub">Ticked in rules/ROADMAP.md when the acceptance tests pass.</p>
<div class="grid">%s</div>
</div></section>""" % (n, len(landed), "" if len(landed) == 1 else "s",
                       "".join(card_html(c) for c in landed)))
    if not cards:
        parts.append("""<section><div class="wrap">
<div class="secno"><b>01</b> &mdash; No cards</div>
<h2>No roadmap cards yet.</h2>
<p class="sub">Add rules/ROADMAP.md and rules/TASKS.md in this project to see cards here.</p>
</div></section>""")

    if p.get("tasks_md"):
        parts.append("""<section id="tasks"><div class="wrap">
<div class="secno"><b>%s</b> &mdash; rules/TASKS.md</div>
<h2>The short list.</h2>
<div class="doc">%s</div>
</div></section>""" % ("%02d" % (len(parts) + 1), md_to_html(p["tasks_md"])))

    if p.get("rules_md"):
        parts.append("""<section id="rules"><div class="wrap">
<div class="secno"><b>%s</b> &mdash; rules/RULES.md</div>
<h2>How agents work here.</h2>
<div class="doc">%s</div>
</div></section>""" % ("%02d" % (len(parts) + 1), md_to_html(p["rules_md"])))

    parts.append("""<section id="roadmap"><div class="wrap">
<div class="secno"><b>%s</b> &mdash; rules/ROADMAP.md</div>
<h2>The full roadmap.</h2>
<div class="doc">%s</div>
</div></section>""" % ("%02d" % (len(parts) + 1),
                      md_to_html(p.get("roadmap_md") or "_No rules/ROADMAP.md in this project._")))

    return page("%s — rules" % p["name"], "\n".join(parts), active="projects")


def index_page(data):
    projects = data["projects"]
    cards_total = sum(p["cards_total"] for p in projects)
    cards_done = sum(p["cards_done"] for p in projects)
    hours_total = sum(float(p["hours_total"] or 0) for p in projects)
    hours_done = sum(float(p["hours_done"] or 0) for p in projects)
    if hours_total == int(hours_total):
        hours_total = int(hours_total)
    if hours_done == int(hours_done):
        hours_done = int(hours_done)
    else:
        hours_done = round(hours_done, 1)
    open_jobs = [p for p in projects if p["cards_open"]]

    stats = """<div class="stats">
<div class="stat"><b>%d / %d</b><span>cards landed</span></div>
<div class="stat"><b>%s / %s h</b><span>hours done</span></div>
<div class="stat"><b>%d</b><span>projects</span></div>
<div class="stat"><b>%d</b><span>with open cards</span></div>
</div>""" % (cards_done, cards_total, fmt_num(hours_done), fmt_num(hours_total),
             len(projects), len(open_jobs))

    parts = ["""<div class="hero"><div class="wrap">
<div class="kicker">Buffy fleet &middot; night projects</div>
<h1>Small cards.<br><em>Landed every night.</em></h1>
<p class="lede">Every project keeps the same small <code>rules/</code> folder: a roadmap of 1 to 2 hour cards with
files and acceptance tests, one short task list for the current card, and a short rules file.
Agents read the rules, do the top unchecked step, tick it, and land the card.</p>
%s
</div></div>""" % stats]

    cards = []
    for i, p in enumerate(projects, 1):
        cur = p.get("current_card")
        goal = p.get("goal") or "No goal line yet."
        cur_line = ("%s &middot; %s" % (esc(cur["id"]), esc(cur["title"]))) if cur else "no open card"
        cards.append("""<article class="card%s">
<div class="id">%02d &middot; %s</div>
<h3><a href="%s.html" style="color:inherit">%s</a></h3>
<p class="goal">%s</p>
<div class="meta"><b>now:</b> %s<br><b>cards:</b> %d / %d landed &middot; <b>hours:</b> %s / %s done</div>
<div class="progress"><i style="width:%d%%"></i></div>
<a class="btn" href="%s.html">Open %s &rarr;</a>
</article>""" % (
            " current" if p["cards_open"] and p.get("has_roadmap") else "",
            i, esc(p["name"]), slug(p["name"]), esc(p["name"]), esc(goal), cur_line,
            p["cards_done"], p["cards_total"], fmt_num(p["hours_done"]), fmt_num(p["hours_total"]),
            fmt_pct(p["cards_done"], p["cards_total"]), slug(p["name"]), esc(p["name"])))
    parts.append("""<section id="projects"><div class="wrap">
<div class="secno"><b>01</b> &mdash; Projects</div>
<h2>%d projects. One shape.</h2>
<p class="sub">Each project has rules/ROADMAP.md, rules/TASKS.md and rules/RULES.md. The current card is highlighted on each page.</p>
<div class="grid">%s</div>
<div style="margin-top:28px"><a class="btn" href="rules.html">Read the rules framework &rarr;</a></div>
</div></section>""" % (len(projects), "".join(cards)))

    rows = []
    for p in projects:
        rows.append("""<tr>
<td><a href="%s.html">%s</a></td>
<td class="num">%d / %d</td>
<td class="num">%s / %s h</td>
<td class="num">%s</td>
<td>%s</td>
</tr>""" % (slug(p["name"]), esc(p["name"]), p["cards_done"], p["cards_total"],
           fmt_num(p["hours_done"]), fmt_num(p["hours_total"]),
           esc(p["current_card_id"] or "-"),
           esc((p.get("current_card") or {}).get("title") or "-")))
    parts.append("""<section id="table"><div class="wrap">
<div class="secno"><b>02</b> &mdash; Counts</div>
<h2>Every project, one table.</h2>
<table><thead><tr><th>Project</th><th>Cards</th><th>Hours</th><th>Now</th><th>Current card</th></tr></thead>
<tbody>%s</tbody></table>
</div></section>""" % "".join(rows))

    parts.append("""<section id="how"><div class="wrap">
<div class="secno"><b>03</b> &mdash; How a night runs</div>
<h2>Read, step, tick, land.</h2>
<div class="grid two">
<div class="card"><div class="id">STEP 1</div><h3>Read rules/RULES.md and rules/TASKS.md</h3>
<p class="goal">Open ROADMAP.md only when the card ends.</p></div>
<div class="card"><div class="id">STEP 2</div><h3>Do the top unchecked step</h3>
<p class="goal">One small step. Then tick it in rules/TASKS.md.</p></div>
<div class="card"><div class="id">STEP 3</div><h3>Land the card</h3>
<p class="goal">When the acceptance tests pass, tick the card in rules/ROADMAP.md.</p></div>
<div class="card"><div class="id">STEP 4</div><h3>Move the next card in</h3>
<p class="goal">Write the next card's steps into rules/TASKS.md and set the Now: line.</p></div>
</div>
</div></section>""")

    return page("Buffy fleet — rules", "\n".join(parts), active="home")


def rules_page(data):
    base = rules_read.read_text(HERE / "PROJECT-RULES.md")
    parts = ["""<div class="hero"><div class="wrap">
<div class="kicker">Rules framework</div>
<h1>The rules text.</h1>
<p class="lede">PROJECT-RULES.md is the shape every project's rules/ folder follows. Below it: the shared rules,
then each project's own rules/RULES.md and the standard night job prompt.</p>
</div></div>"""]
    parts.append("""<section id="framework"><div class="wrap">
<div class="secno"><b>01</b> &mdash; PROJECT-RULES.md</div>
<h2>The shape of rules/.</h2>
<div class="doc">%s</div>
</div></section>""" % md_to_html(base or "_PROJECT-RULES.md not found._"))
    parts.append("""<section id="prompt"><div class="wrap">
<div class="secno"><b>02</b> &mdash; Night job prompt</div>
<h2>What rules_queue.py puts on each job.</h2>
<div class="doc"><pre><code>%s</code></pre></div>
</div></section>""" % esc(rules_queue_prompt()))
    docs = []
    for p in data["projects"]:
        if p.get("rules_md"):
            docs.append('<h2>%s &mdash; rules/RULES.md</h2>%s' % (esc(p["name"]), md_to_html(p["rules_md"])))
    parts.append("""<section id="project-rules"><div class="wrap">
<div class="secno"><b>03</b> &mdash; Project rules</div>
<h2>How each project works.</h2>
<div class="doc">%s</div>
</div></section>""" % ("".join(docs) or "<p>No project rules/RULES.md found.</p>"))
    return page("Rules — Buffy fleet", "\n".join(parts), active="rules")


def rules_queue_prompt():
    try:
        import rules_queue
        return rules_queue.PROMPT
    except Exception:
        return ("Read rules/RULES.md and rules/TASKS.md in this folder. Do the top unchecked step in rules/TASKS.md "
                "and tick it. When a card lands, tick it in rules/ROADMAP.md and move the next card's steps into rules/TASKS.md.")


def build_site(out_dir, manifest=None):
    data = rules_read.build(manifest=manifest)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []

    def write(name, content):
        path = out / name
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(name)

    write("style.css", CSS.strip() + "\n")
    write("index.html", index_page(data))
    write("rules.html", rules_page(data))
    for p in data["projects"]:
        write(slug(p["name"]) + ".html", project_page(p, data["projects"]))
    return data, written


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render the static rules site into rules-site/.")
    ap.add_argument("--out", default=str(HERE / "rules-site"), help="output folder (default: rules-site/)")
    ap.add_argument("--projects", help="manifest file (default: rules_projects.json)")
    args = ap.parse_args(argv)
    data, written = build_site(args.out, manifest=args.projects)
    print("rules_site: wrote %d files to %s" % (len(written), args.out))
    for p in data["projects"]:
        print("  %-14s cards %d/%d  hours %s/%s  -> %s.html" % (
            p["name"], p["cards_done"], p["cards_total"], p["hours_done"], p["hours_total"], slug(p["name"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
