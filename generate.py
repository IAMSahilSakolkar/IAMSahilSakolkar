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

    text(32, 40, "Telemetry", "h")
    text(868, 40, "updated " + datetime.date.today().isoformat(), "d", 'text-anchor="end"')
    vitals = [("contributions, past year", cal["totalContributions"]),
              ("public repositories", u["repositories"]["totalCount"]), ("best streak", f"{best}d")]
    for i, (label, value) in enumerate(vitals):
        text(32 + i*290, 92, value, "big")
        text(32 + i*290, 116, label, "d")

    out.append('<path d="M32 138H868" stroke="#3a1418"/>')
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:4]
    for i, (name, size) in enumerate(top):
        y = 170 + i*28
        pct = size / total
        text(32, y, cut(name, 16))
        out.append(f'<rect x="180" y="{y-9}" width="620" height="6" fill="#2a0d10"/>'
                   f'<rect x="180" y="{y-9}" width="{620*pct:.0f}" height="6" fill="#ff3b47"/>')
        text(868, y, f"{pct:.0%}", "d", 'text-anchor="end"')

    y1 = 170 + max(len(top), 1)*28
    out.append(f'<path d="M32 {y1}H868" stroke="#3a1418"/>')
    shades = ["#1d0b0d", "#4a161b", "#85222b", "#c22f3a", "#ff3b47"]
    for i, w in enumerate(cal["weeks"][-53:]):
        for j, d in enumerate(w["contributionDays"][:7]):
            n = d["contributionCount"]
            lvl = 0 if n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4
            out.append(f'<rect x="{32+i*15.85:.1f}" y="{y1+20+j*15}" width="12" height="12" rx="2" fill="{shades[lvl]}"/>')
    H = y1 + 148
    css = ("text{font-family:Consolas,Menlo,monospace;font-size:15px}.w{fill:#f0d9da}.d{fill:#a0777a}"
           ".h{fill:#ff3b47;font-size:17px}.big{font-size:40px;font-weight:bold;fill:#fff5f5}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {H}" width="900" height="{H}"><style>{css}</style>'
            f'<rect width="900" height="{H}" rx="12" fill="#0d0506"/>' + "".join(out) + '</svg>')

is_demo = "--demo" in sys.argv
user = demo() if is_demo else fetch()
open("dashboard.svg", "w", encoding="utf-8").write(render(user))
