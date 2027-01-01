#!/usr/bin/env python3
"""Builds README.md and assets/sos/*.svg from data/profile.json and the GitHub API.
Missing data is shown as unavailable, never estimated."""
import base64, datetime as dt, json, os, random, re, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT/"data/profile.json").read_text(encoding="utf-8"))
USER, TOKEN = CFG["user"], os.getenv("GITHUB_TOKEN")
RED, BG, IVORY, PANEL, DEEP = "#B5122A", "#111111", "#F5F0E6", "#343434", "#800020"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
FONT = TTFont(ROOT/"fonts/Jacquard12-Regular.ttf")
GLYPHS, CMAP = FONT.getGlyphSet(), FONT.getBestCmap()

def head(s, x, y, size, fill=IVORY):
    "Jacquard 12 as paths, because GitHub images cannot load web fonts."
    out, cur = [], 0
    for ch in s:
        g = GLYPHS[CMAP.get(ord(ch), ".notdef")]
        pen = SVGPathPen(GLYPHS); g.draw(pen)
        out.append(f'<path transform="translate({cur} 0)" d="{pen.getCommands()}"/>')
        cur += g.width
    k = size / FONT["head"].unitsPerEm
    return f'<g fill="{fill}" transform="translate({x} {y}) scale({k} {-k})">{"".join(out)}</g>'

def text(s, x, y, size=14, fill=IVORY, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" xml:space="preserve" {extra}>{escape(str(s))}</text>'

def save(name, h, body):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}">
<style>.d{{opacity:0;animation:d .2s forwards}}@keyframes d{{to{{opacity:1}}}}
.s{{animation:s 6s linear infinite}}@keyframes s{{from{{transform:translateY(0)}}to{{transform:translateY(190px)}}}}
.o{{animation:o .2s forwards}}@keyframes o{{to{{opacity:0}}}}
.f{{animation:f 2.4s ease-in-out infinite}}@keyframes f{{50%{{opacity:.25}}}}
.b{{animation:b 1s steps(1) infinite}}@keyframes b{{50%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.d{{opacity:1}}.o{{opacity:0}}}}</style>
<defs><pattern id="g" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="{PANEL}" stroke-opacity=".45"/></pattern></defs>
<rect width="900" height="{h}" fill="{BG}"/><rect width="900" height="{h}" fill="url(#g)"/>
<rect x="1" y="1" width="898" height="{h-2}" fill="none" stroke="{DEEP}" stroke-width="2"/>{body}</svg>'''
    (ROOT/"assets/sos"/f"{name}.svg").write_text(svg, encoding="utf-8")

def get(url, data=None):
    h = {"User-Agent": USER}
    if TOKEN and "api.github.com" in url: h["Authorization"] = f"Bearer {TOKEN}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=30) as r:
            return r.read()
    except Exception as e:
        print("unavailable:", url, e)

def fetch():
    repos, page = [], 1
    while True:
        raw = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        if raw is None: repos = None; break
        batch = json.loads(raw); repos += batch; page += 1
        if len(batch) < 100: break
    if repos is not None:
        repos = [r for r in repos if not re.search("gesture", r["name"] + str(r["description"]), re.I)]
    cal = None
    if TOKEN:
        q = "query($u:String!){user(login:$u){contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
        raw = get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode())
        if raw: cal = ((json.loads(raw).get("data") or {}).get("user") or {}).get("contributionsCollection")
    return repos, cal, get(f"https://github.com/{USER}.png?size=320")

def hero(avatar):
    pic = text("photo unavailable", 642, 180, 13)
    if avatar:
        mime = "png" if avatar[:4] == b"\x89PNG" else "jpeg"
        pic = f'<image x="620" y="60" width="220" height="220" href="data:image/{mime};base64,{base64.b64encode(avatar).decode()}"/>'
    corners = "".join(f'<path d="{d}" fill="none" stroke="{RED}" stroke-width="3"/>' for d in
        ("M606 76V46H636", "M824 46H854V76", "M606 264V294H636", "M824 294H854V264"))
    # each character shows a random symbol, then decrypts in turn
    code, n = "", 0
    for row, line in enumerate(["i want to build", "what i want to use"]):
        for col, ch in enumerate(line):
            if ch == " ": continue
            x, y, t = 40 + col*28, 120 + row*60, .6 + n*.09
            code += text(random.choice("{}[]/*-+#<>_\\"), x, y, 44, IVORY, f'font-weight="700" class="o" style="animation-delay:{t:.2f}s"')
            code += text(ch, x, y, 44, IVORY, f'font-weight="700" class="d" style="animation-delay:{t:.2f}s"')
            n += 1
    save("hero", 400, code + head("Sahil Sakolkar", 38, 260, 58, RED)
      + text("AI/ML STUDENT | DEVELOPER | AGENTIC AI ENTHUSIAST", 40, 295, 15)
      + text("Engineering intelligent systems, exploring autonomy", 40, 330, 13, "#bdb8b0")
      + text("and building what I believe should exist.", 40, 350, 13, "#bdb8b0")
      + pic + corners + f'<rect class="s" x="620" y="65" width="220" height="2" fill="{RED}"/>')

def analytics(repos, cal):
    b = head("Analytics", 30, 55, 48)
    n = len(repos) if repos is not None else "unavailable"
    commits = cal["totalCommitContributions"] if cal else "unavailable"
    total = cal["contributionCalendar"]["totalContributions"] if cal else "unavailable"
    b += text(f"public repos: {n}    commits (past year): {commits}    contributions (past year): {total}", 30, 85, 13)
    if cal:  # isometric block landscape
        weeks = cal["contributionCalendar"]["weeks"]
        top = max([d["contributionCount"] for w in weeks for d in w["contributionDays"]] + [1])
        for i, w in enumerate(weeks):
            for d in w["contributionDays"]:
                j = dt.date.fromisoformat(d["date"]).isoweekday() % 7
                c = d["contributionCount"]; hh = 3 + 55 * c / top if c else 2
                x, y = 100 + i*13 - j*9, 170 + i*2.1 + j*8
                face = RED if c else PANEL
                b += (f'<path d="M{x} {y-hh}l11 2v{hh}l-11 -2z" fill="{DEEP if c else "#222"}"/>'
                      f'<path d="M{x+11} {y+2-hh}l-8 7v{hh}l8 -7z" fill="#4a0013"/>'
                      f'<path d="M{x} {y-hh}l11 2l-8 7l-11 -2z" fill="{face}"/>')
    else:
        b += text("Contribution graph unavailable: run the workflow once.", 30, 210)
    # languages by primary language of own (non-fork) repositories
    b += head("Languages", 30, 385, 34) + text("primary language per non-fork repo", 30, 405, 11, "#bdb8b0")
    langs = {}
    for r in repos or []:
        if r["language"] and not r["fork"]: langs[r["language"]] = langs.get(r["language"], 0) + 1
    s, off = sum(langs.values()), 0
    for i, (name, c) in enumerate(sorted(langs.items(), key=lambda p: -p[1])[:6]):
        col = [RED, IVORY, DEEP, "#8a8580", "#d9667a", PANEL][i]; pct = 100*c/s
        for dy in range(10, -1, -1):
            b += (f'<ellipse cx="110" cy="{470+dy}" rx="70" ry="40" fill="none" stroke="{col}" stroke-width="24" pathLength="100" '
                  f'stroke-dasharray="{pct} {100-pct}" stroke-dashoffset="{-off}" opacity="{1 if dy == 0 else .45}"/>')
        off += pct
        b += f'<rect x="215" y="{426+i*19}" width="10" height="10" fill="{col}"/>' + text(f"{name} {pct:.0f}%", 232, 436+i*19, 12)
    if not s: b += text("unavailable", 30, 450, 12)
    # cumulative creation dates of current public repositories
    b += head("Repository growth", 450, 385, 34) + text("current public repos by creation month", 450, 405, 11, "#bdb8b0")
    months = {}
    for r in repos or []: months[r["created_at"][:7]] = months.get(r["created_at"][:7], 0) + 1
    keys, run = sorted(months), 0
    step = 400 / max(len(keys), 1); w = min(step*.7, 30)
    for i, k in enumerate(keys):
        run += months[k]; hh = 100*run/len(repos); x = 450 + i*step
        b += (f'<rect x="{x}" y="{535-hh}" width="{w}" height="{hh}" fill="{RED}"/>'
              f'<path d="M{x} {535-hh}l5 -5h{w}v{hh}l-5 5v{-hh}z" fill="{DEEP}"/>')
    b += text(f"{keys[0]} to {keys[-1]}  ({run} total)", 450, 555, 11) if keys else text("unavailable", 450, 450, 12)
    save("analytics", 575, b)

def matrix(p, repo, idx):
    b = head(p["title"], 30, 55, 38)
    if repo:
        desc = repo["description"] or "No description on GitHub."
        tags = ", ".join(([repo["language"]] if repo["language"] else []) + repo.get("topics", [])) or "no tags"
        info = [desc[i:i+52] for i in range(0, min(len(desc), 156), 52)] + ["", "tags: " + tags[:46], "last push: " + repo["pushed_at"][:10]]
    else:
        info = ["No matching public repository found."]
    info += ["status (manual): " + (p.get("status") or "not set")]
    b += "".join(text(l, 30, 90+i*20, 13) for i, l in enumerate(info))
    # character matrix: pattern and symbol set differ per project
    sym = ["01<>", "#@%&", "{}[]", "*+/-"][idx % 4]
    for y in range(9):
        for x in range(21):
            X, Y = x-10, (y-4)*2
            v = [abs(X)+abs(Y), max(abs(X), abs(Y)), (X*X+Y*Y) >> 3, X+Y+40][idx % 4]
            if v % 4 < 2:
                b += text(random.choice(sym), 590+x*13, 45+y*20, 15, RED if v % 8 < 2 else IVORY, f'class="f" style="animation-delay:{(x+y)*.08:.2f}s"')
    save(f"project-{idx}", 240, b)

def panels():
    q = CFG["quotes"]
    b = head("Field Notes // Personal Log", 30, 55, 40)
    if not q: b += text("> awaiting first log entry_", 30, 105, 18)
    for i, s in enumerate(q):
        b += "".join(text(c, 30+j*13.2, 105+i*55, 22, extra=f'class="d" style="animation-delay:{i*2+j*.07:.2f}s"') for j, c in enumerate(f"“{s}”"))
        b += text("— Sahil Sakolkar", 30, 130+i*55, 13, RED)
    save("philosophy", 100+max(len(q),1)*55, b)
    cmds = ["help      about  projects  analytics  github  contact", "about     AI/ML student, developer", "engineer. innovate. automate."]
    b = "".join(text(("> " if i < 2 else "") + c, 30, 45+i*30, 15, IVORY if i < 2 else RED, f'class="d" style="animation-delay:{i}s"') for i, c in enumerate(cmds))
    save("terminal", 145, b + f'<rect class="b" x="30" y="115" width="10" height="17" fill="{RED}"/>')

def readme(repos):
    u = f"https://github.com/{USER}"
    img = lambda n, alt: f'<img src="assets/sos/{n}.svg" width="100%" alt="{escape(alt, {chr(34): "&quot;"})}">'
    md = [img("hero", "i want to build what i want to use. Sahil Sakolkar, AI/ML student and developer."), "",
          '<p align="center"><a href="#projects">Projects</a> · <a href="#analytics">Analytics</a> · <a href="#terminal">Terminal</a> · <a href="#contact">Contact</a></p>', "", "## Mission profile", "", "- Education: first-year BTech, AI and Machine Learning", "- Focus: AI/ML, agentic AI, automation and web development", "", "## Projects", ""]
    byname = {r["name"].lower(): r for r in repos or []}
    for i, p in enumerate(CFG["projects"]):
        r = byname.get(p["repo"].lower())
        card = img(f"project-{i}", p["title"])
        md += [f'<a href="{r["html_url"]}">{card}</a>' if r else card, ""]
    used = {p["repo"].lower() for p in CFG["projects"]} | {USER.lower()}
    recent = sorted((r for r in repos or [] if r["name"].lower() not in used and not r["fork"]), key=lambda r: r["pushed_at"], reverse=True)[:6]
    if recent:
        md += ["### Recently updated", ""] + [f'- [{r["name"]}]({r["html_url"]}), last push {r["pushed_at"][:10]}' for r in recent] + [""]
    langs = sorted({r["language"] for r in repos or [] if r["language"]})
    md += ["## Tech arsenal", "", "| Area | Tools |", "| --- | --- |"] + [f"| {k} | {', '.join(v)} |" for k, v in {"Programming languages": langs, **CFG["arsenal"]}.items() if v] + [""]
    md += ["## Analytics", "", img("analytics", "GitHub analytics dashboard"), ""]
    if CFG["milestones"]:
        md += ["### Development progress (maintained by hand)", ""] + [f"- {m}" for m in CFG["milestones"]] + [""]
    md += [img("philosophy", " ".join(CFG["quotes"])), "", "## Terminal", "", img("terminal", "Terminal panel"), ""]
    for cmd, out in [("about", "Exploring agentic systems and building intelligent solutions."), ("projects", "[Jump to projects](#projects)"),
                     ("analytics", "[Jump to analytics](#analytics)"), ("github", f"[{USER}]({u})"), ("contact", "[Jump to contact](#contact)")]:
        md += [f"<details><summary><code>&gt; {cmd}</code></summary>", "", out, "", "</details>"]
    md += ["", "## Contact", "", f'[Portfolio]({CFG["portfolio"]}) · [LinkedIn]({CFG["linkedin"]}) · [Instagram]({CFG["instagram"]}) · [Email](mailto:{CFG["email"]})', ""]
    (ROOT/"README.md").write_text("\n".join(md), encoding="utf-8")

if __name__ == "__main__":
    repos, cal, avatar = fetch()
    # In CI, keep the last good build instead of publishing an empty one.
    if os.getenv("CI") and (repos is None or cal is None):
        raise SystemExit("GitHub data unavailable; nothing changed.")
    hero(avatar); analytics(repos, cal); panels()
    byname = {r["name"].lower(): r for r in repos or []}
    for i, p in enumerate(CFG["projects"]): matrix(p, byname.get(p["repo"].lower()), i)
    readme(repos); print("built")
