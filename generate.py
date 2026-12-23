import base64, json, os, sys, datetime, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "your-username")
Q = """query($u:String!){user(login:$u){name bio avatarUrl followers{totalCount}
repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
nodes{name description url stargazerCount languages(first:6){edges{size node{name}}}
defaultBranchRef{target{... on Commit{history(first:1){nodes{messageHeadline committedDate}}}}}}}
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""

def fetch():
    body = json.dumps({"query": Q, "variables": {"u": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    res = json.load(urllib.request.urlopen(req))
    if res.get("errors"): sys.exit(str(res["errors"]))
    return res["data"]["user"]

def demo():
    repo = lambda n, l: {"name": n, "description": "Sample description", "url": "#", "stargazerCount": 0,
                         "languages": {"edges": [{"size": 100, "node": {"name": l}}]},
                         "defaultBranchRef": {"target": {"history": {"nodes": [{"messageHeadline": "Sample commit", "committedDate": "2026-12-20"}]}}}}
    return {"name": "YOUR NAME", "bio": "Student. Learning by building.", "avatarUrl": None, "followers": {"totalCount": 3},
        "repositories": {"totalCount": 3, "nodes": [repo("project-one", "Python"), repo("project-two", "HTML"), repo("project-three", "JavaScript")]},
        "contributionsCollection": {"contributionCalendar": {"totalContributions": 120,
            "weeks": [{"contributionDays": [{"contributionCount": (i * 7) % 6}]} for i in range(53)]}}}

def cut(s, n):
    s = s or ""
    return escape(s if len(s) <= n else s[:n-1] + "…")

def render(u):
    out = []
    def text(x, y, s, cls="w", extra=""):
        out.append(f'<text x="{x}" y="{y}" class="{cls}" {extra}>{s}</text>')
    def panel(y, h, title):
        out.append(f'<rect x="24" y="{y}" width="852" height="{h}" fill="none" stroke="#7a1f27" stroke-dasharray="7 4"/>'
                   f'<rect x="40" y="{y-9}" width="{len(title)*9+16}" height="18" fill="#0d0506"/>')
        text(48, y+5, title, "g")

    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1

    text(24, 34, f"$ ./mission-control --operator {escape(USER)}", "g type")
    text(876, 34, "● LIVE", "a blink", 'text-anchor="end"')
    for i, step in enumerate(["indexing repositories", "measuring languages", "tracing commits", "rendering interface"]):
        y = 62 + i*22
        text(24, y, f"[{step}]".ljust(28), "d")
        text(280, y, "█"*34, "g type", f'style="animation-delay:{i*0.6}s"')
        text(876, y, "DONE", "a", f'text-anchor="end"')
    panel(160, 150, "OPERATOR ID")
    url = u.get("avatarUrl")
    if url:
        with urllib.request.urlopen(url + "&s=200") as res:
            data = base64.b64encode(res.read()).decode()
            mime = res.headers.get_content_type()
        out.append(f'<image x="44" y="177" width="116" height="116" href="data:{mime};base64,{data}" style="filter:grayscale(1)"/>')
    out.append('<rect x="44" y="177" width="116" height="116" fill="#ff3b47" opacity=".25"/>')
    for y in range(179, 293, 5):
        out.append(f'<rect x="44" y="{y}" width="116" height="1" fill="#000" opacity=".5"/>')
    out.append('<path d="M54 202v-15h15M135 187h15v15M150 268v15h-15M69 283H54v-15" fill="none" stroke="#fff5f5" stroke-width="2" class="blink"/>')
    text(184, 215, cut(u["name"] or USER, 30), "big")
    text(184, 244, "@" + escape(USER), "g")
    text(184, 268, cut(u["bio"] or "Building and learning.", 70), "d")
    text(184, 292, "STATUS: BUILDING | LEARNING | SHIPPING", "a")

    panel(322 + 0, 86, "VITALS")
    vitals = [("CONTRIBUTIONS / YR", cal["totalContributions"]), ("PUBLIC REPOS", u["repositories"]["totalCount"]),
              ("STARS", sum(r["stargazerCount"] for r in repos)), ("FOLLOWERS", u["followers"]["totalCount"])]
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    vitals.append(("BEST STREAK", f"{best}d"))
    for i, (label, value) in enumerate(vitals):
        text(52 + i*168, 368, value, "big")
        text(52 + i*168, 392, label, "d")

    shown = repos[:8]
    h = 34 + 28*max(len(shown), 1)
    panel(434, h, "PROJECT BAY")
    for i, r in enumerate(shown):
        y = 468 + i*28
        lang = r["languages"]["edges"][0]["node"]["name"] if r["languages"]["edges"] else "-"
        text(44, y, f"{i+1:02}", "d")
        text(84, y, cut(r["name"], 26))
        text(350, y, cut(r["description"] or "no description yet", 42), "d")
        text(856, y, cut(lang, 14), "g", 'text-anchor="end"')

    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    y0 = 434 + h + 28
    panel(y0, 34 + 26*max(len(top), 1), "SKILL MATRIX")
    for i, (name, size) in enumerate(top):
        y = y0 + 34 + i*26
        pct = size / total
        text(44, y, cut(name, 16))
        out.append(f'<rect x="220" y="{y-12}" width="560" height="12" fill="#2a0d10"/>'
                   f'<rect class="grow" x="220" y="{y-12}" width="{560*pct:.0f}" height="12" fill="#ff3b47"/>')
        text(856, y, f"{pct:.0%}", "d", 'text-anchor="end"')

    y1 = y0 + 34 + 26*max(len(top), 1) + 28
    panel(y1, 120, "HEAT TRACE / 53 WEEKS")
    for i, w in enumerate(cal["weeks"][-53:]):
        for j, d in enumerate(w["contributionDays"][:7]):
            n = d["contributionCount"]
            ch, cls = (".", "d") if n == 0 else (":", "d") if n < 3 else ("+", "g") if n < 6 else ("#", "g") if n < 10 else ("@", "w")
            text(44 + i*15.4, y1 + 24 + j*14, ch, cls)
    y2 = y1 + 148
    panel(y2, 210, "RADAR")
    cx, cy = 150, y2 + 108
    for rad in (30, 58, 86):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="none" stroke="#7a1f27" stroke-dasharray="3 4"/>')
    out.append(f'<path d="M{cx} {cy}L{cx} {cy-86}A86 86 0 0 1 {cx+61} {cy-61}Z" fill="#ff3b47" opacity=".35">'
               f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="4s" repeatCount="indefinite"/></path>')
    for i, r in enumerate(shown):
        x, y = cx + (25 + i*8) * [1, -.7, .2, -.9, .8, -.3, .6, -.5][i], cy + (25 + i*7) * [-.5, .6, .9, -.3, .4, -.9, -.6, .7][i]
        out.append(f'<circle class="blink" style="animation-delay:{i*0.2}s" cx="{x:.0f}" cy="{y:.0f}" r="3" fill="#fff5f5"/>')
    text(280, y2 + 36, "LATEST COMMITS", "a")
    log = []
    for r in repos:
        ref = r.get("defaultBranchRef") if r["name"].lower() != USER.lower() else None
        for c in (ref["target"]["history"]["nodes"] if ref else []):
            log.append((c["committedDate"][:10], r["name"], c["messageHeadline"]))
    for i, (day, name, msg) in enumerate(sorted(log, reverse=True)[:6]):
        text(280, y2 + 66 + i*24, f"{day}  {cut(name, 20)} :: {cut(msg, 28)}", "d" if i else "w")
    H = y2 + 274
    text(24, H-18, "$ awaiting next build", "g")
    out.append(f'<rect class="blink" x="236" y="{H-32}" width="10" height="17" fill="#ff3b47"/>')
    text(876, H-18, "updated " + datetime.date.today().isoformat(), "d", 'text-anchor="end"')

    css = ("text{font-family:Consolas,Menlo,monospace;font-size:15px}.w{fill:#f0d9da}.d{fill:#a0777a}.g{fill:#ff3b47}.a{fill:#ffb547}"
           ".big{font-size:32px;font-weight:bold;fill:#fff5f5}.blink{animation:b 1s steps(1) infinite}@keyframes b{50%{opacity:0}}"
           ".type{animation:t 2s steps(40) both}@keyframes t{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}"
           ".grow{transform-box:fill-box;transform-origin:left;animation:g 1.5s ease-out both}@keyframes g{from{transform:scaleX(0)}}"
           ".scan{animation:s 6s linear infinite}@keyframes s{to{transform:translateY(" + str(H) + "px)}}")
    for i, (name, color) in enumerate([("builder", "#ffb547"), ("tracer", "#ff6fae"), ("tester", "#5ad1ff")]):
        pts = [(600, 200), (760, H*0.45), (420, H*0.7), (700, H*0.85)]
        pts = pts[i:] + pts[:i]
        path = ";".join(f"{x:.0f} {y:.0f}" for x, y in pts + pts[:1])
        out.append(f'<g><animateTransform attributeName="transform" type="translate" values="{path}" dur="{18+i*5}s" repeatCount="indefinite"/>'
                   f'<path d="M0 0l4 16 4-6 7-1z" fill="{color}"/><rect x="12" y="12" width="76" height="17" fill="{color}"/>'
                   f'<text x="16" y="25" style="font-size:12px;fill:#000">[{name}]</text></g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {H}" width="900" height="{H}"><style>{css}</style>'
            f'<rect width="900" height="{H}" rx="12" fill="#0d0506"/>' + "".join(out) +
            '<rect class="scan" width="900" height="3" fill="#ff3b47" opacity=".12"/></svg>')

is_demo = "--demo" in sys.argv
user = demo() if is_demo else fetch()
open("dashboard.svg", "w", encoding="utf-8").write(render(user))
if not is_demo:
    links = " · ".join(f'[{r["name"]}]({r["url"]})' for r in user["repositories"]["nodes"][:8])
    open("README.md", "w", encoding="utf-8").write(f'<p align="center"><img src="./dashboard.svg" alt="{USER} dashboard" width="100%"></p>\n\n<p align="center">{links}</p>\n')
