#!/usr/bin/env python3
"""Builds assets/sos/watch.svg and README.md from public GitHub data."""
import base64, datetime as dt, html, json, os, random, re, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parent.parent
USER, TOKEN = "IAMSahilSakolkar", os.getenv("GITHUB_TOKEN")
RED, BG, IVORY, DIM, DEEP = "#B5122A", "#111111", "#F5F0E6", "#8f8a84", "#800020"
FONT = TTFont(ROOT/"fonts/Jacquard12-Regular.ttf")
GL, CMAP = FONT.getGlyphSet(), FONT.getBestCmap()
random.seed(7)

def get(url):
    h = {"User-Agent": USER}
    if TOKEN and "api.github.com" in url: h["Authorization"] = f"Bearer {TOKEN}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r: return r.read()
    except Exception as e: print("skip", url, e)

def repos():
    raw = get(f"https://api.github.com/users/{USER}/repos?per_page=100")
    if raw:
        out = [{"name": r["name"], "desc": r["description"] or "", "lang": r["language"] or "", "pushed": r["pushed_at"]} for r in json.loads(raw) if not r["fork"]]
    else:  # public page fallback
        page = (get(f"https://github.com/{USER}?tab=repositories&type=source") or b"").decode()
        out = []
        for li in re.findall(r'<li[^>]*itemprop="owns".*?</li>', page, re.S):
            f = lambda p: (m := re.search(p, li, re.S)) and html.unescape(m[1].strip()) or ""
            out.append({"name": f(r'itemprop="name codeRepository"[^>]*>(.*?)</a>'), "desc": f(r'itemprop="description">(.*?)</p>'),
                        "lang": f(r'itemprop="programmingLanguage">(.*?)<'), "pushed": f(r'datetime="(.*?)"')})
    out = [r for r in out if r["name"] and r["name"] != USER and not re.search("gesture", r["name"] + r["desc"], re.I)]
    return sorted(out, key=lambda r: r["pushed"], reverse=True)

def contributions():
    page = (get(f"https://github.com/users/{USER}/contributions") or b"").decode()
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(\d+|No) contribution', page))
    days = []
    for tag in re.findall(r'<td[^>]*data-date[^>]*>', page):
        d, i = re.search(r'data-date="([\d-]+)"', tag), re.search(r'id="([^"]+)"', tag)
        if d and i and i[1] in tips: days.append((d[1], 0 if tips[i[1]] == "No" else int(tips[i[1]])))
    return sorted(days)

def count(kind, q):
    raw = get(f"https://api.github.com/search/{kind}?q={q}&per_page=1")
    return json.loads(raw)["total_count"] if raw else None

def T(s, x, y, size=13, fill=IVORY, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" xml:space="preserve" {extra}>{escape(str(s))}</text>'

def H(s, x, y, size, fill=IVORY):
    p, cur = "", 0
    for ch in s:
        g = GL[CMAP.get(ord(ch), ".notdef")]; pen = SVGPathPen(GL); g.draw(pen)
        p += f'<path transform="translate({cur} 0)" d="{pen.getCommands()}"/>'; cur += g.width
    k = size / FONT["head"].unitsPerEm
    return f'<g fill="{fill}" transform="translate({x} {y}) scale({k} {-k})">{p}</g>'

def panel(y, h, title, x=20, w=860):
    t = f"+--[ {title} ]"
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{DEEP}" stroke-dasharray="6 4"/>'
            f'<rect x="{x+10}" y="{y-9}" width="{len(t)*7.9+8}" height="18" fill="{BG}"/>' + T(t, x+14, y+4, 13, RED))

def commits_log():
    raw = get(f"https://api.github.com/search/commits?q=author:{USER}&sort=author-date&per_page=30")
    return [(c["commit"]["author"]["date"][:10], c["repository"]["name"], c["commit"]["message"].split("\n")[0])
            for c in json.loads(raw)["items"] if c["repository"]["name"] != USER and not re.search("gesture", c["repository"]["name"] + c["commit"]["message"], re.I)][:5] if raw else []

def header():
    b, glyphs = "", "01<>{}[]#@%&*+-/\\|"
    for col in range(43):  # matrix rain behind the heading
        delay = -random.random()*6
        trail = "".join(T(random.choice(glyphs), 26+col*20, j*16, 13, RED, f'opacity="{j/12:.2f}"') for j in range(1, 11))
        b += f'<g class="rain" style="animation-delay:{delay:.2f}s;animation-duration:{random.uniform(4,8):.1f}s">{trail}</g>'
    b = f'<g clip-path="url(#head)" opacity=".45">{b}</g>'
    for row, (line, size, step, y) in enumerate([("SAHIL SAKOLKAR", 54, 44, 80), ("i want to build what i want to use", 20, 14, 125)]):
        x0 = 450 - len(line)*step/2
        for i, ch in enumerate(line):
            if ch == " ": continue
            t = .5 + i*.08 + row*.8
            base = f'font-weight="700" text-anchor="middle"'
            b += T(random.choice(glyphs), x0+i*step+step/2, y, size, RED, f'{base} class="o" style="animation-delay:{t:.2f}s"')
            b += T(ch, x0+i*step+step/2, y, size, IVORY, f'{base} class="d" style="animation-delay:{t:.2f}s"')
    return b

def build(rs, days, commits, prs, avatar):
    b = header()
    b += T(f"root@s-os:~# ./build --subject {USER}", 25, 168, 12)
    for i, job in enumerate(["profile", "projects", "matrix", "telemetry"]):
        yy, t = 190+i*18, .4+i*.5
        noise = "".join(random.choice("01{}[]<>#*+-/|") for _ in range(70))
        b += (T(job, 25, yy, 12, RED) + T(noise, 125, yy, 12, DEEP, f'class="o" style="animation-delay:{t+1}s"')
              + T("#"*70, 125, yy, 12, RED, f'class="d" style="animation-delay:{t+1}s"') + T("[ DONE ]", 810, yy, 12, IVORY, f'class="d" style="animation-delay:{t+1}s"'))
    b += '<g transform="translate(0 100)">'
    # identity
    b += panel(175, 210, "SUBJECT DOSSIER")
    x = 45
    if avatar:
        mime = "png" if avatar[:4] == b"\x89PNG" else "jpeg"
        b += f'<image x="45" y="200" width="160" height="160" filter="url(#red)" href="data:image/{mime};base64,{base64.b64encode(avatar).decode()}"/><rect x="45" y="200" width="160" height="160" fill="url(#scan)"/><rect class="sweep" x="45" y="200" width="160" height="2" fill="{IVORY}"/>'
        x = 235
    langs = {}
    for r in rs:
        if r["lang"]: langs[r["lang"]] = langs.get(r["lang"], 0) + 1
    top = sorted(langs.items(), key=lambda p: -p[1])
    rows = [("role", "AI/ML student | developer"), ("education", "BTech AIML, first year"), ("focus", "agentic AI, automation, web"),
            ("latest", rs[0]["name"] if rs else "-"), ("languages", ", ".join(n for n, _ in top[:4]) or "-"), ("repos", len(rs))]
    b += T("@" + USER, x, 215, 16, RED)
    for i, (k, v) in enumerate(rows):
        b += T(k.ljust(13, "."), x, 245+i*23, 13, DIM) + T(v, x+115, 245+i*23)
    # telemetry
    run = best = 0
    for _, c in days:
        run = run+1 if c else 0; best = max(best, run)
    now = 0
    for _, c in reversed(days[:-1] if days and not days[-1][1] else days):
        if not c: break
        now += 1
    stats = [(sum(c for _, c in days) if days else None, "contributions"), (commits, "commits"), (prs, "pull requests"),
             (f"{now}d" if days else None, "streak now"), (f"{best}d" if days else None, "streak best")]
    stats = [s for s in stats if s[0] is not None]
    b += panel(415, 95, "TELEMETRY // LAST 365 DAYS")
    for i, (v, k) in enumerate(stats):
        xx = 45 + i*(830/len(stats)); b += T(v, xx, 468, 30, IVORY, 'font-weight="700"') + T("> " + k, xx, 490, 11, RED)
    # repositories
    show = rs[:12]
    y = 540
    b += panel(y, 30 + len(show)*22, "TRACKED ASSETS")
    for i, r in enumerate(show):
        yy = y+30+i*22; d = r["desc"] or "-"
        b += T(f"{i+1:02}", 40, yy, 12, RED) + T(r["name"][:30], 72, yy, 12) + T(d[:52] + (".." if len(d) > 52 else ""), 305, yy, 12, DIM) + T(r["lang"], 770, yy, 12, DIM)
    y += 60 + len(show)*22
    # ASCII character matrix: one identity per project
    cards = rs[:8]; rows = (len(cards)+3)//4
    b += panel(y, 20 + rows*150, "CHARACTER MATRIX // PROJECT ID")
    for n, r in enumerate(cards):
        cx, cy = 42+(n%4)*210, y+30+(n//4)*150
        sym = ["01<>", "#@%&", "{}[]", "*+/-"][n%4]
        for gy in range(7):
            for gx in range(17):
                X, Y = gx-8, (gy-3)*2
                v = [abs(X)+abs(Y), max(abs(X), abs(Y)), (X*X+Y*Y)>>3, X+Y+40][n%4]
                if v % 4 < 2:
                    b += T(random.choice(sym), cx+gx*10, cy+gy*15, 12, RED if v%8 < 2 else IVORY, f'class="f" style="animation-delay:{(gx+gy)*.1:.1f}s"')
        b += T(r["name"][:22], cx, cy+120, 12, RED)
    y += 50 + rows*150
    # languages
    total = sum(langs.values())
    b += panel(y, 40 + len(top[:5])*26, "SIGNAL ANALYSIS")
    for i, (n, c) in enumerate(top[:5]):
        yy = y+44+i*26; w = 600*c/total
        b += T(n, 45, yy) + f'<rect x="170" y="{yy-11}" width="600" height="12" fill="#262626"/><rect class="grow" x="170" y="{yy-11}" width="{w}" height="12" fill="{RED}"/>' + T(f"{100*c/total:.0f}%", 790, yy)
    y += 70 + len(top[:5])*26
    b += panel(y, 85, "TECH ARSENAL")
    b += T("languages".ljust(13, "."), 45, y+35, 13, DIM) + T("  ".join(f"[{n}]" for n, _ in top), 165, y+35)
    b += T("platforms".ljust(13, "."), 45, y+62, 13, DIM) + T("[GitHub]  [Vercel]", 165, y+62)
    y += 115
    if days:
        b += panel(y, 220, "ACTIVITY SURVEILLANCE // 3D")
        first = dt.date.fromisoformat(days[0][0]); peak = max(c for _, c in days) or 1
        cells = []
        for d, c in days:
            off = (dt.date.fromisoformat(d) - first).days + first.isoweekday() % 7
            cells.append((off//7, off%7, c))
        for w, j, c in sorted(cells, key=lambda q: (q[1], q[0])):
            hh = 3 + 50*c/peak if c else 2
            xx, yy = 110+w*13.5-j*9, y+80+w*1.2+j*9
            b += (f'<path d="M{xx} {yy-hh}v{hh}l11 1v{-hh}z" fill="{DEEP if c else "#222"}"/><path d="M{xx+11} {yy+1-hh}v{hh}l-7 6v{-hh}z" fill="#3d0010"/>'
                  f'<path d="M{xx} {yy-hh}l11 1l-7 6l-11 -1z" fill="{RED if c else "#343434"}"/>')
        y += 250
    log = commits_log()
    if log:
        b += panel(y, 25 + len(log)*22, "INTERCEPT LOG // LATEST COMMITS")
        for i, (d, r, m) in enumerate(log):
            b += T(f"[{d}] {r[:24]} :: {m[:55]}", 45, y+30+i*22, 12)
        y += 55 + len(log)*22
    b += panel(y, 60, "FIELD NOTES // PERSONAL LOG") + T("> awaiting first log entry_", 45, y+36, 13, DIM)
    y += 90
    b += panel(y, 85, "TERMINAL") + T("> help     about  projects  arsenal  github  contact", 45, y+33) + T("engineer. innovate. automate.", 45, y+62, 13, RED)
    y += 115
    b += T("data: " + dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), 25, y, 11, DIM) + f'<rect class="blink" x="870" y="{y-11}" width="8" height="13" fill="{RED}"/>'
    b += '</g>'
    h = y + 120
    css = ".d{opacity:0;animation:d .1s forwards}.o{animation:o .1s forwards}@keyframes d{to{opacity:1}}@keyframes o{to{opacity:0}}.rain{animation:r linear infinite}@keyframes r{from{transform:translateY(-175px)}to{transform:translateY(160px)}}.sweep{animation:s 3s linear infinite}@keyframes s{to{transform:translateY(158px)}}.grow{transform-origin:170px;animation:g 1.5s ease-out}@keyframes g{from{transform:scaleX(0)}}.f{animation:f 2.4s ease-in-out infinite}@keyframes f{50%{opacity:.2}}.blink{animation:b 1s steps(1) infinite}@keyframes b{50%{opacity:0}}@media(prefers-reduced-motion:reduce){*{animation:none!important}.d{opacity:1}.o,.rain{opacity:0}}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}" font-family="ui-monospace,Menlo,Consolas,monospace"><style>{css}</style>'
           f'<defs><clipPath id="head"><rect x="10" y="10" width="880" height="140"/></clipPath><pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="{BG}" opacity=".45"/></pattern>'
           '<filter id="red"><feColorMatrix type="matrix" values=".25 .6 .1 0 0  .02 .06 .01 0 0  .05 .12 .02 0 0  0 0 0 1 0"/></filter></defs>'
           f'<rect width="900" height="{h}" fill="{BG}"/>{b}</svg>')
    (ROOT/"assets/sos/watch.svg").write_text(svg, encoding="utf-8")
    (ROOT/"README.md").write_text(f'<img src="assets/sos/watch.svg" width="100%" alt="Sahil Sakolkar: i want to build what i want to use">\n\n<p align="center"><a href="https://simpplysahil.vercel.app/">Portfolio</a> · <a href="https://www.linkedin.com/in/sahil-sakolkar-20am1508">LinkedIn</a> · <a href="https://www.instagram.com/_simpplysahil/">Instagram</a> · <a href="mailto:sahilsakolkar000@gmail.com">Email</a></p>\n', encoding="utf-8")

rs, days = repos(), contributions()
if not rs or not days: raise SystemExit("GitHub data unavailable; kept the previous build.")
build(rs, days, count("commits", f"author:{USER}"), count("issues", f"author:{USER}+type:pr"), get(f"https://github.com/{USER}.png?size=320"))
print("repos", len(rs), "days", len(days), "total", sum(c for _, c in days))
