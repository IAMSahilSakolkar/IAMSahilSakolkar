import base64, json, os, sys, datetime, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "your-username")
Q = """query($u:String!){user(login:$u){name bio avatarUrl followers{totalCount}
repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
nodes{name description url stargazerCount languages(first:6){edges{size node{name}}}
defaultBranchRef{target{... on Commit{history(first:1){nodes{messageHeadline committedDate}}}}}}}
contributionsCollection{totalCommitContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""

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
        "contributionsCollection": {"totalCommitContributions": 90, "totalPullRequestContributions": 0, "contributionCalendar": {"totalContributions": 120,
            "weeks": [{"contributionDays": [{"contributionCount": (i * 7) % 6}]} for i in range(53)]}}}

def cut(s, n):
    s = s or ""
    return escape(s if len(s) <= n else s[:n-1] + "…")

def render(u):
    out = []
    def text(x, y, s, cls="w", extra=""):
        out.append(f'<text x="{x}" y="{y}" class="{cls}" {extra}>{s}</text>')

    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)

    now = 0
    for n in (days[:-1] if days and not days[-1] else days)[::-1]:
        if not n: break
        now += 1
    col = u["contributionsCollection"]
    def box(y, h, title, tag):
        out.append(f'<rect x="24" y="{y}" width="852" height="{h}" fill="none" stroke="#4a4745" stroke-dasharray="7 4"/>')
        out.append(f'<rect x="40" y="{y-9}" width="{len(title)*9+36}" height="18" fill="#050505"/>')
        out.append(f'<rect x="{830-len(tag)*9}" y="{y-9}" width="{len(tag)*9+36}" height="18" fill="#050505"/>')
        text(44, y+5, f"[ {title} ]", "w")
        text(862, y+5, f"[ {tag} ]", "h", 'text-anchor="end"')
    box(20, 118, "TELEMETRY", "LAST 365 DAYS")
    vitals = [("contributions", cal["totalContributions"]), ("commits", col["totalCommitContributions"]),
              ("pull_requests", col["totalPullRequestContributions"]), ("streak_now", f"{now}d"), ("streak_best", f"{best}d")]
    for i, (label, value) in enumerate(vitals):
        text(48 + i*168, 88, value, "big")
        text(48 + i*168, 116, "> " + label.upper(), "d")
    for i, w in enumerate(cal["weeks"][-53:]):
        for j, d in enumerate(w["contributionDays"][:7]):
            n = d["contributionCount"]
            lvl = 0 if n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4
            fill = ["#141313", "#4a2124", "#7d2c32", "#ab373f", "#d8434b"][lvl]
            out.append(f'<rect x="{32+i*15.85:.1f}" y="{158+j*15}" width="12" height="12" fill="{fill}"/>')
    shown = [r for r in repos if r["name"].lower() != USER.lower()][:6]
    y0 = 290
    h = 30 + 28*max(len(shown), 1)
    box(y0, h, "TRACKED ASSETS", f'{u["repositories"]["totalCount"]} PUBLIC REPOS')
    for i, r in enumerate(shown):
        y = y0 + 34 + i*28
        lang = r["languages"]["edges"][0]["node"]["name"] if r["languages"]["edges"] else "-"
        text(44, y, f"{i+1:02}", "h")
        text(84, y, cut(r["name"], 24))
        text(330, y, cut(r["description"] or "-- no description --", 44), "d")
        text(856, y, cut(lang, 16), "h", 'text-anchor="end"')
    y1 = y0 + h + 30
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:4]
    box(y1, 30 + 26*max(len(top), 1), "LANGUAGE SIGNALS", "BY BYTES")
    for i, (name, size) in enumerate(top):
        y = y1 + 34 + i*26
        pct = size / total
        text(44, y, cut(name, 16))
        out.append(f'<rect x="220" y="{y-9}" width="570" height="6" fill="#1b1a1a"/><rect x="220" y="{y-9}" width="{570*pct:.0f}" height="6" fill="#d8434b"/>')
        text(856, y, f"{pct:.0%}", "d", 'text-anchor="end"')
    H = y1 + 30 + 26*max(len(top), 1) + 40
    text(24, H-14, "$ awaiting next build", "h")
    text(876, H-14, "updated " + datetime.date.today().isoformat(), "d", 'text-anchor="end"')
    css = ("text{font-family:Consolas,Menlo,monospace;font-size:14px}.w{fill:#ece9e4}.d{fill:#8c8884}"
           ".h{fill:#d8434b}.big{font-size:38px;font-weight:bold;fill:#ece9e4}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {H}" width="900" height="{H}"><style>{css}</style>'
            f'<rect width="900" height="{H}" fill="#050505"/>' + "".join(out) + '</svg>')

is_demo = "--demo" in sys.argv
user = demo() if is_demo else fetch()
open("dashboard.svg", "w", encoding="utf-8").write(render(user))
