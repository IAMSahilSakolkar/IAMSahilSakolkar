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

G = "01<>{}[]#@%&*+-/\\|"
def dec(s, x, y, size, step, start=0, fill=IVORY):
    "monospace text that keeps decrypting from random symbols"
    out = ""
    for i, ch in enumerate(s):
        if ch == " ": continue
        a = f'font-weight="700" text-anchor="middle" style="animation-delay:{start+i*.07:.2f}s"'
        out += T(random.choice(G), x+i*step+step/2, y, size, RED, a + ' class="o"') + T(ch, x+i*step+step/2, y, size, fill, a + ' class="d"')
    return out

def title(s, y, size):
    w = sum(GL[CMAP[ord(c)]].width for c in s) * size / FONT["head"].unitsPerEm
    return H(s, 450 - w/2, y, size)

def hover(name, x, y, size, step):
    "plain name; decrypts while the cursor is on it"
    out = f'<g class="nm"><rect x="{x}" y="{y-size}" width="{len(name)*step}" height="{size+6}" fill="transparent"/>'
    for i, ch in enumerate(name):
        a = f'font-weight="700" text-anchor="middle" style="animation-delay:{i*.05:.2f}s"'
        cx = x+i*step+step/2
        out += T(random.choice(G), cx, y, size, RED, a + ' class="o"') + T(ch, cx, y, size, IVORY, a + ' class="d"')
    return out + "</g>"

def wrap(s, n):
    lines = [""]
    for w in s.split():
        if lines[-1] and len(lines[-1]) + len(w) >= n: lines.append("")
        lines[-1] = (lines[-1] + " " + w).strip()
    return lines[:2]

def prism(x, y, w, h, top=RED, front=DEEP, side="#3d0010", d=8):
    return (f'<path d="M{x} {y-h}h{w}v{h}h{-w}z" fill="{front}"/><path d="M{x+w} {y-h}l{d} {-d*.6}v{h}l{-d} {d*.6}z" fill="{side}"/>'
            f'<path d="M{x} {y-h}l{d} {-d*.6}h{w}l{-d} {d*.6}z" fill="{top}"/>')

def cursor(name, color, x, y, i):
    return (f'<g transform="translate({x} {y})"><g class="c{i}"><path d="M0 0l0 15l4 -4l3 7l3 -1l-3 -7h6z" fill="{color}"/>'
            f'<rect x="11" y="17" width="{len(name)*7+12}" height="15" fill="{color}"/>' + T(f"[{name}]", 14, 28, 10, BG, 'font-weight="700"') + '</g></g>')

def portrait(data, x0, y0, size):
    "the profile photo redrawn with matrix characters"
    try: from PIL import Image
    except ImportError:
        import subprocess, sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow==12.0.0"]); from PIL import Image
    import io
    N, M = 52, 36
    im = Image.open(io.BytesIO(data)).convert("L").resize((N, M))
    out = ""
    for y in range(M):
        for x in range(N):
            v = min(1, max(0, (im.getpixel((x, y))/255-.5)*1.35+.5))
            ch = random.choice(["  ", "..", ":-", "+*", "10", "%&", "#@"][min(6, int(v*7))])
            if ch != " ":
                out += T(ch, x0+x*size/N, y0+(y+1)*size/M, 6, IVORY if v > .72 else "#e5485d" if v > .45 else RED, 'font-weight="700"')
    return out

def room(y):
    "blocky robot coding at a desk, animated with CSS only"
    r = lambda x, yy, w, h, c, extra="": f'<rect x="{x}" y="{y+yy}" width="{w}" height="{h}" fill="{c}" {extra}/>'
    box = lambda x, yy, w, h, top, front, side, d=12: prism(x, y+yy, w, h, top, front, side, d)
    b = r(22, 10, 856, 280, "#1c1215")
    b += r(60, 35, 190, 125, DEEP) + r(68, 43, 174, 109, "#0b1026")
    for i in range(16): b += r(78+i*37%155, 52+i*29%85, 3, 3, IVORY, f'class="blip" style="animation-delay:{i*.3:.1f}s"')
    b += r(205, 55, 20, 20, IVORY) + box(630, 95, 200, 8, "#6b452b", "#5a3a24", "#3b2012")
    for i, c in enumerate([RED, IVORY, DEEP, "#8f8a84", RED, "#343434", IVORY]): b += box(645+i*25, 87, 16, 40+i%3*8, c, c, "#222", 6)
    b += r(700, 115, 85, 95, RED) + r(708, 123, 69, 79, BG)
    for i in range(4): b += r(718+i*4, 135+i*16, 48-i*8, 5, IVORY)
    # robot
    b += box(400, 225, 100, 70, "#a3263a", DEEP, "#3d0010", 18)
    b += r(447, 45, 6, 26, "#8f8a84") + box(438, 47, 24, 18, "#e5485d", RED, DEEP, 7)
    b += box(392, 155, 116, 85, "#ffffff", IVORY, "#b9b4ab", 22) + r(402, 80, 96, 50, BG)
    for x in (418, 464): b += r(x, 95, 18, 18, RED, 'class="eye"')
    # desk and things
    b += box(70, 250, 760, 22, "#6b452b", "#5a3a24", "#3b2012", 22)
    b += box(360, 226, 180, 10, "#b9b4ab", "#8f8a84", "#6f6a64", 16)
    for i in range(14): b += r(372+i*11, 219, 8, 4, "#222", f'class="key" style="animation-delay:{(i*5%14)*.08:.2f}s"')
    for i, x in enumerate((345, 525)):
        b += f'<g class="hand{i}">{box(x, 210, 30, 20, "#ffffff", IVORY, "#b9b4ab", 10)}</g>'
    # open laptop: lid seen from behind, between the robot's hands
    b += box(383, 220, 134, 62, "#d8d4cc", "#8f8a84", "#5f5b56", 8) + r(389, 164, 122, 50, IVORY)
    b += H("S//OS", 450 - sum(GL[CMAP[ord(c)]].width for c in "S//OS")*36/FONT["head"].unitsPerEm/2, y+201, 36, RED) + r(383, 220, 134, 6, "#343434")
    b += box(600, 228, 34, 40, "#3b2012", IVORY, "#b9b4ab") + r(646, 196, 12, 22, IVORY)
    for i in range(3): b += r(611+i*5, 170-i*4, 6, 6, "#8f8a84", f'class="steam" style="animation-delay:{i*.6}s"')
    b += box(140, 228, 46, 34, "#b5603f", "#9c4a2f", "#6e3320")
    for x, h in ((128, 62), (150, 80), (174, 66)): b += box(x, 228-h+30, 26, 26, "#55a04e", "#3f7d3a", "#2c5a29", 9)
    b += box(245, 228, 85, 12, "#e5485d", RED, DEEP) + box(250, 216, 78, 12, "#b9b4ab", "#8f8a84", "#6f6a64") + box(242, 204, 82, 12, "#a3263a", DEEP, "#3d0010")
    b += r(783, 150, 8, 78, "#343434") + box(745, 160, 70, 24, "#e5485d", RED, DEEP)
    b += f'<path class="blip" d="M750 {y+160}h60l25 68h-110z" fill="#ffd98a" opacity=".16"/>'
    return b

def matrix_title(text, y, size):
    "matrix rain, then each Jacquard letter decrypts from random symbols (loops)"
    k = size / FONT["head"].unitsPerEm
    widths = [GL[CMAP[ord(c)]].width * k for c in text]
    x = 450 - sum(widths)/2
    rain = ""
    for col in range(43):
        trail = "".join(T(random.choice(G), 26+col*20, j*14, 12, RED, f'opacity="{j/12:.2f}"') for j in range(1, 11))
        rain += f'<g class="rain" style="animation-delay:{-random.random()*6:.2f}s;animation-duration:{random.uniform(3,7):.1f}s">{trail}</g>'
    out = f'<svg x="10" y="5" width="880" height="95" viewBox="10 5 880 95" overflow="hidden" opacity=".75">{rain}</svg>'
    for i, (c, w) in enumerate(zip(text, widths)):
        if c != " ":
            d = f"animation-delay:{i*.09:.2f}s"
            out += (f'<g class="o" style="{d}">' + T(random.choice(G), x+w/2, y-12, size*.55, RED, 'text-anchor="middle" font-weight="700"') + '</g>'
                    + f'<g class="d" style="{d}">' + H(c, x, y, size) + '</g>')
        x += w
    return out

def build(rs, days, commits, prs, avatar):
    b = matrix_title("Sahil Sakolkar", 78, 78) + dec("“i want to build what i want to use”", 225, 112, 18, 12.5)
    b += T(f"root@s-os:~# ./swarm --build README.md --subject {USER}", 25, 145, 12)
    for i, (job, note) in enumerate([("architect","frames + assets"),("scout","dossier + sweep"),("scraper","telemetry + activity"),("painter","language signals"),("auditor","commit intercepts")]):
        y = 170+i*18; col = [RED,IVORY,"#e0793a","#d9668a","#d6a33a"][i]
        noise = "".join(random.choice(G) for _ in range(44))
        b += T(job, 25, y, 12, col) + T(noise, 110, y, 12, DEEP, 'class="noise"') + T("100%", 450, y, 12, RED) + T("// "+note, 500, y, 12, DIM) + T("[ DONE ]", 815, y, 12)
    # photo + dossier
    b += panel(280, 230, "CAM-01 // LIVE", 20, 250) + panel(280, 230, "SUBJECT DOSSIER", 285, 595)
    if avatar:
        b += portrait(avatar, 55, 300, 180) + f'<rect class="scanline" x="55" y="300" width="180" height="2" fill="{IVORY}" opacity=".6"/>'
    b += T(">> FACE LOCK: SUBJECT IDENTIFIED", 40, 500, 11, RED)
    langs = {}
    for r in rs:
        if r["lang"]: langs[r["lang"]] = langs.get(r["lang"], 0) + 1
    top = sorted(langs.items(), key=lambda p: -p[1])[:5]
    b += T("SAHIL SAKOLKAR", 305, 315, 22, IVORY, 'font-weight="700"') + T("@"+USER, 305, 336, 13, RED) + T('"i want to build what i want to use"', 305, 362, 12, DIM)
    for i, (k, v) in enumerate([("STATUS","BUILDING | LEARNING | SHIPPING"),("ROLE","AI/ML student | developer"),("EDUCATION","BTech AIML, first year"),("FOCUS","agentic AI, automation, web"),("MACHINE","ASUS Zephyrus G14"),("LAST_TARGET", rs[0]["name"]),("ASSETS", f"{len(rs)} public repos")]):
        y = 388+i*18; b += T(k.ljust(14,"."), 305, y, 12, DIM) + T(v, 420, y, 12)
    # telemetry
    run = best = 0
    for _, c in days:
        run = run+1 if c else 0; best = max(best, run)
    now = 0
    for _, c in reversed(days[:-1] if not days[-1][1] else days):
        if not c: break
        now += 1
    st = [(sum(c for _, c in days),"CONTRIBUTIONS"),(commits,"COMMITS"),(prs,"PULL_REQUESTS"),(f"{now}d","STREAK_NOW"),(f"{best}d","STREAK_BEST")]
    st = [v for v in st if v[0] is not None]
    b += room(535) + panel(535, 300, "WORKSTATION // ALWAYS BUILDING")
    b += '<g transform="translate(0 325)">'
    b += panel(535, 85, "TELEMETRY // LAST 365 DAYS")
    for i, (v, k) in enumerate(st):
        x = 45+i*830/len(st); b += T(v, x, 585, 28, IVORY, 'font-weight="700"') + T("> "+k, x, 606, 11, RED)
    # all projects, names decrypting
    y = 650; h = 30+len(rs)*46
    b += panel(y, h, f"TRACKED ASSETS // {len(rs)} PUBLIC REPOS")
    for i, r in enumerate(rs):
        yy = y+34+i*46; name = r["name"][:24]
        b += T(f"{i+1:02}", 40, yy, 12, RED) + hover(name, 70, yy, 15, 10)
        for j, line in enumerate(wrap(r["desc"] or "no description on GitHub", 55)):
            b += T(line, 330, yy+j*16, 12, DIM)
        b += T(r["lang"] or "-", 775, yy, 12) + T(r["pushed"][:10], 775, yy+16, 10, RED)
    y += h+30
    # 3D language donut + rotating sweep
    b += panel(y, 220, "SIGNAL ANALYSIS // 3D LANGUAGE MIX", 20, 520) + panel(y, 220, "SWEEP // REPOS", 555, 325)
    total, off = sum(langs.values()), 0
    for i, (n, c) in enumerate(top):
        pct = 100*c/total; col = [RED, IVORY, DEEP, "#8f8a84", "#d9667a"][i]
        for dy in range(20, -1, -1):
            b += f'<ellipse cx="170" cy="{y+100+dy}" rx="95" ry="48" fill="none" stroke="{col}" stroke-width="34" pathLength="100" stroke-dasharray="{pct} {100-pct}" stroke-dashoffset="{-off}" opacity="{1 if dy==0 else .4}"/>'
        off += pct
        b += f'<rect x="330" y="{y+60+i*26}" width="11" height="11" fill="{col}"/>' + T(f"{n} {pct:.0f}%", 350, y+70+i*26, 13)
    rings = "".join(f'<circle r="{r}" fill="none" stroke="{DEEP}" stroke-width="1.5" stroke-dasharray="3 5"/>' for r in (40, 80, 120))
    blips = "".join(f'<g transform="rotate({n*137}) translate({35+n*17%85} 0)"><circle class="blip" r="5" fill="{IVORY}" style="animation-delay:{n*.6}s"/>' + T(n+1, 8, 4, 16, RED) + '</g>' for n in range(len(rs)))
    sweep = f'<g class="spin"><path d="M0 0L120 0A120 120 0 0 0 85 -85z" fill="{RED}" opacity=".45"/><path d="M0 0H120" stroke="{RED}" stroke-width="3"/></g>'
    b += f'<g transform="translate(718 {y+115}) scale(1 .62)">{rings}{sweep}{blips}</g>'
    y += 250
    # 3D monthly graph
    months = {}
    for d, c in days: months[d[:7]] = months.get(d[:7], 0) + c
    ms = list(months.items())[-12:]; mx = max(v for _, v in ms) or 1
    b += panel(y, 190, "GROWTH // CONTRIBUTIONS PER MONTH")
    for i, (m, v) in enumerate(ms):
        x = 55+i*68; hh = 4+110*v/mx
        b += f'<g class="rise" style="transform-origin:0 {y+160}px">{prism(x, y+160, 30, hh, d=12)}</g>' + T(v, x+6, y+152-hh-6, 11) + T(m[2:], x, y+178, 10, DIM)
    y += 220
    # 3D activity landscape
    b += panel(y, 280, "ACTIVITY SURVEILLANCE // 53 WEEKS // 3D")
    first = dt.date.fromisoformat(days[0][0]); peak = max(c for _, c in days) or 1
    cells = []
    for d, c in days:
        o = (dt.date.fromisoformat(d)-first).days + first.isoweekday() % 7
        cells.append((o % 7, o//7, c))
    for j, w, c in sorted(cells):
        x, yy = 135+w*13.6-j*14, y+90+w*1.5+j*13
        hh = 12+80*c/peak if c else 3
        b += prism(x, yy, 10, hh, RED if c else "#343434", DEEP if c else "#242424", "#3d0010" if c else "#1a1a1a", 9)
    y += 310
    log = commits_log()
    b += panel(y, 25+len(log)*22, "INTERCEPT LOG // LATEST COMMITS")
    for i, (d, r, m) in enumerate(log): b += T(f"[{d}] {r[:24]} :: {m[:55]}", 45, y+30+i*22, 12)
    y += 55+len(log)*22
    b += T("DATA LAST CHANGED " + dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), 25, y, 11, DIM)
    for i, (n, col, x, yy) in enumerate([("architect",RED,340,590),("scout",IVORY,700,760),("scraper","#e0793a",760,y-880),("painter","#d9668a",420,y-640),("auditor","#d6a33a",740,y-70)]):
        b += cursor(n, col, x, yy, i)
    b += '</g>'
    h = y+345
    css = (".d{opacity:0;animation:d 9s infinite}.o{animation:o 9s infinite}@keyframes d{0%,14%{opacity:0}15%,100%{opacity:1}}@keyframes o{0%,14%{opacity:1}15%,100%{opacity:0}}.eye{animation:ey 4s infinite}@keyframes ey{0%,92%{opacity:1}94%,98%{opacity:.1}}.key{animation:ky 1.1s infinite}@keyframes ky{0%,12%{fill:#e5485d}20%{fill:#222}}.hand0{animation:hd .36s ease-in-out infinite alternate}.hand1{animation:hd .36s ease-in-out .18s infinite alternate}@keyframes hd{to{transform:translateY(-14px)}}.steam{animation:st 1.8s ease-out infinite}@keyframes st{from{opacity:.9}to{opacity:0;transform:translateY(-26px)}}"
           ".rain{animation:rn linear infinite}@keyframes rn{from{transform:translateY(-140px)}to{transform:translateY(110px)}}"
           ".spin{animation:spin 4s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}.blip{animation:bl 2s infinite}@keyframes bl{50%{opacity:.25}}"
           ".scanline{animation:sl 3s linear infinite}@keyframes sl{to{transform:translateY(178px)}}.rise{animation:ri 1.6s ease-out}@keyframes ri{from{transform:scaleY(0)}}"
           + "".join(f".c{i}{{animation:c{i} {7+i}s ease-in-out infinite alternate}}@keyframes c{i}{{33%{{transform:translate({dx}px,{dy}px)}}66%{{transform:translate({-dy}px,{dx//3}px)}}}}" for i, (dx, dy) in enumerate([(110,30),(-150,50),(-90,-40),(130,-30),(-200,-20)]))
           + "@media(prefers-reduced-motion:reduce){*{animation:none!important}.d{opacity:1}.o,.rain{opacity:0}}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}" font-family="ui-monospace,Menlo,Consolas,monospace"><style>{css}</style>'
           f'<defs><pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="{BG}" opacity=".45"/></pattern>'
           '<filter id="red"><feColorMatrix type="matrix" values=".3 .65 .12 0 0  .02 .06 .01 0 0  .05 .1 .02 0 0  0 0 0 1 0"/></filter></defs>'
           f'<rect width="900" height="{h}" fill="{BG}"/>{b}</svg>')
    (ROOT/"assets/sos/watch.svg").write_text(svg, encoding="utf-8")

rs, days = repos(), contributions()
if not rs or not days: raise SystemExit("GitHub data unavailable; kept the previous build.")
build(rs, days, count("commits", f"author:{USER}"), count("issues", f"author:{USER}+type:pr"), get(f"https://github.com/{USER}.png?size=320"))
print("repos", len(rs), "days", len(days), "total", sum(c for _, c in days))

URL = "https://iamsahilsakolkar.github.io/IAMSahilSakolkar/"
(ROOT/"README.md").write_text(f'<a href="{URL}"><img src="assets/sos/watch.svg" width="100%" alt="Sahil Sakolkar: i want to build what i want to use"></a>\n\n'
    f'<p align="center"><a href="{URL}">Open the interactive version</a> · <a href="https://simpplysahil.vercel.app/">Portfolio</a> · <a href="https://www.linkedin.com/in/sahil-sakolkar-20am1508">LinkedIn</a> · <a href="https://www.instagram.com/_simpplysahil/">Instagram</a> · <a href="mailto:sahilsakolkar000@gmail.com">Email</a></p>\n', encoding="utf-8")
page = ROOT/"docs/index.html"
data = json.dumps({"repos": rs, "days": days, "log": commits_log()}).replace("</", "<\\/")
page.write_text(re.sub(r"const D=.*?,\$=s=>", lambda m: "const D=" + data + ",$=s=>", page.read_text(encoding="utf-8"), count=1), encoding="utf-8")

# clickable list of every public repo under the dashboard (HTML links: markdown is not parsed inside <p>)
links = " · ".join(f'<a href="https://github.com/{USER}/{r["name"]}">{r["name"]}</a>' for r in rs)
with open(ROOT/"README.md", "a", encoding="utf-8") as f:
    f.write(f'\n<p align="center">{links}</p>\n\n<p align="center"><a href="https://github.com/{USER}?tab=repositories">all repositories</a></p>\n')
