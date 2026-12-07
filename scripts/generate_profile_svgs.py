#!/usr/bin/env python3
"""Generate PandaBangumi-style GitHub profile statistics SVGs."""
import json
import os
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

USER = "nodesire7"
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = Path(".")

def api(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "nodesire7-profile-svg-generator",
    })
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)

today = date.today()
start = today - timedelta(days=365)
query = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first:10, orderBy:{field:SIZE, direction:DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection(from:$from, to:$to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""
data = api("https://api.github.com/graphql", {
    "query": query,
    "variables": {
        "login": USER,
        "from": start.isoformat() + "T00:00:00Z",
        "to": today.isoformat() + "T23:59:59Z",
    },
})
if data.get("errors"):
    raise RuntimeError(json.dumps(data["errors"]))
user = data["data"]["user"]
repos = user["repositories"]
contrib = user["contributionsCollection"]
total_stars = sum(r["stargazerCount"] for r in repos["nodes"])
total_forks = sum(r["forkCount"] for r in repos["nodes"])
languages = {}
for repo in repos["nodes"]:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        languages[name] = languages.get(name, 0) + edge["size"]
top_languages = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:7]
language_total = sum(languages.values()) or 1

def esc(value):
    return escape(str(value))

def stats_svg():
    W,H=1200,286
    items=[
        ("公开仓库",repos["totalCount"],"PUBLIC REPOSITORIES"),
        ("获得 Stars",total_stars,"TOTAL STARS"),
        ("Forks",total_forks,"TOTAL FORKS"),
        ("年度提交",contrib["totalCommitContributions"],"COMMITS / 365 DAYS"),
    ]
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
       '<title id="t">GitHub 开发数据</title><desc id="d">Live repository, star, fork, commit and language statistics generated from GitHub GraphQL API.</desc>',
       '<rect x="1" y="1" width="1198" height="284" rx="5" fill="#fff" stroke="#e5e5e5"/>',
       '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Microsoft YaHei,sans-serif">']
    # left card
    s += ['<rect x="14" y="14" width="566" height="258" rx="4" fill="#fff" stroke="#e8e8e8"/>',
          '<rect x="14" y="14" width="566" height="4" fill="#f09199"/>',
          '<text x="34" y="48" font-size="17" font-weight="600" fill="#333">GitHub 统计</text>',
          '<text x="558" y="47" text-anchor="end" font-size="10" letter-spacing="1" fill="#aaa">ACCOUNT OVERVIEW</text>']
    positions=[(34,88),(310,88),(34,184),(310,184)]
    for (label,value,sub),(x,y) in zip(items,positions):
        s += [f'<text x="{x}" y="{y}" font-size="11" fill="#999">{esc(label)}</text>',
              f'<text x="{x}" y="{y+39}" font-size="31" font-weight="700" fill="#333">{int(value):,}</text>',
              f'<text x="{x}" y="{y+57}" font-size="9" letter-spacing=".6" fill="#d7838c">{sub}</text>']
    # right card
    s += ['<rect x="620" y="14" width="566" height="258" rx="4" fill="#fff" stroke="#e8e8e8"/>',
          '<rect x="620" y="14" width="566" height="4" fill="#f09199"/>',
          '<text x="640" y="48" font-size="17" font-weight="600" fill="#333">常用编程语言</text>',
          '<text x="1164" y="47" text-anchor="end" font-size="10" letter-spacing="1" fill="#aaa">LANGUAGE BREAKDOWN</text>']
    colors=["#f09199","#e7a4ab","#d9b0b4","#c7a9b2","#b7a6bd","#a4b1c4","#9bb8c7"]
    y=78
    for i,(name,size) in enumerate(top_languages):
        pct=size/language_total*100
        col=colors[i%len(colors)]
        s += [f'<text x="640" y="{y+10}" font-size="12" fill="#555">{esc(name)}</text>',
              f'<rect x="790" y="{y}" width="280" height="11" rx="2" fill="#f3f3f3"/>',
              f'<rect x="790" y="{y}" width="{280*pct/100:.1f}" height="11" rx="2" fill="{col}"/>',
              f'<text x="1158" y="{y+10}" text-anchor="end" font-size="11" fill="#777">{pct:.1f}%</text>']
        y += 25
    s += ['</g></svg>']
    return "".join(s)

def contribution_svg():
    calendar=contrib["contributionCalendar"]
    weeks=calendar["weeks"]
    days=[d for w in weeks for d in w["contributionDays"]]
    max_count=max([d["contributionCount"] for d in days] or [1])
    colors=["#f4f4f4","#f8e3e5","#f3c6cb","#eda3ab","#e77f8b"]
    def level(n):
        if n==0:return colors[0]
        ratio=n/max_count
        return colors[1] if ratio<=.25 else colors[2] if ratio<=.5 else colors[3] if ratio<=.75 else colors[4]
    W,H=1200,220
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
       '<title id="t">GitHub 贡献记录</title><desc id="d">GitHub contribution calendar for the past year, rendered in a consistent Bangumi-inspired pink and white card.</desc>',
       '<rect x="1" y="1" width="1198" height="218" rx="5" fill="#fff" stroke="#e5e5e5"/>',
       '<rect x="1" y="1" width="1198" height="4" fill="#f09199"/>',
       '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Microsoft YaHei,sans-serif">',
       '<text x="24" y="34" font-size="17" font-weight="600" fill="#333">过去一年贡献记录</text>',
       f'<text x="1176" y="34" text-anchor="end" font-size="13" fill="#d7838c">{calendar["totalContributions"]:,} 次贡献</text>',
       '<text x="24" y="75" font-size="10" fill="#999">周日</text><text x="24" y="99" font-size="10" fill="#999">周二</text><text x="24" y="123" font-size="10" fill="#999">周四</text><text x="24" y="147" font-size="10" fill="#999">周六</text>']
    x0=74;y0=58;cell=13;gap=4
    for wi,w in enumerate(weeks[-53:]):
        for day in w["contributionDays"]:
            dt=date.fromisoformat(day["date"])
            row=(dt.weekday()+1)%7
            x=x0+wi*(cell+gap);y=y0+row*(cell+gap)
            s.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{level(day["contributionCount"])}"><title>{day["date"]}: {day["contributionCount"]} 次</title></rect>')
    s += ['<text x="74" y="188" font-size="10" fill="#aaa">过去 12 个月</text>',
          '<text x="1176" y="188" text-anchor="end" font-size="10" fill="#aaa">数据来自 GitHub Contributions</text>',
          '</g></svg>']
    return "".join(s)

(OUT/"profile-stats.svg").write_text(stats_svg(),encoding="utf-8")
(OUT/"contribution-record.svg").write_text(contribution_svg(),encoding="utf-8")
print("Generated profile-stats.svg and contribution-record.svg")
