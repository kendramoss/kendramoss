"""Draw a GitHub stats card (public repos and public activity only).

Usage: GITHUB_TOKEN=... python scripts/stats_card.py <login> <out.svg>
"""
import json
import os
import sys
import urllib.request
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions
      totalIssueContributions totalPullRequestReviewContributions
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}"""

SKIP_LANGS = {"Dockerfile", "Makefile", "Batchfile"}


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def card(login, u):
    c = u["contributionsCollection"]
    repos = u["repositories"]["nodes"]
    stats = [
        ("Stars earned", sum(r["stargazerCount"] for r in repos)),
        ("Commits this year", c["totalCommitContributions"]),
        ("Pull requests", c["totalPullRequestContributions"]),
        ("Issues opened", c["totalIssueContributions"]),
        ("Public repos", u["repositories"]["totalCount"]),
    ]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            if name in SKIP_LANGS:
                continue
            col = e["node"]["color"] or "#8b949e"
            langs[name] = (langs.get(name, (0, col))[0] + e["size"], col)
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
    total = sum(v[0] for _, v in top) or 1

    W, H = 495, 195
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="GitHub stats for {escape(login)}">',
           '<style>text{font-family:"Segoe UI",Ubuntu,Helvetica,Arial,sans-serif;fill:#24292f}'
           '.t{font-size:17px;font-weight:600;fill:#2f6fd6}.l{font-size:13px}'
           '.v{font-size:13px;font-weight:700}.s{font-size:11px;fill:#57606a}</style>',
           f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="#ffffff" stroke="#d0d7de"/>',
           f'<text x="25" y="35" class="t">{escape(login)}\'s GitHub stats</text>']
    for i, (label, val) in enumerate(stats):
        y = 68 + i * 25
        out.append(f'<text x="25" y="{y}" class="l">{label}</text>'
                   f'<text x="200" y="{y}" class="v" text-anchor="end">{val:,}</text>')

    # Top languages: stacked bar + legend on the right.
    x0, bw = 240, 230
    out.append(f'<text x="{x0}" y="62" class="l" style="font-weight:600">Top languages (public repos)</text>')
    out.append(f'<clipPath id="r"><rect x="{x0}" y="74" width="{bw}" height="8" rx="4"/></clipPath>'
               '<g clip-path="url(#r)">')
    x = x0
    for name, (size, col) in top:
        w = bw * size / total
        out.append(f'<rect x="{x:.1f}" y="74" width="{w + 0.5:.1f}" height="8" fill="{col}"/>')
        x += w
    out.append('</g>')
    for i, (name, (size, col)) in enumerate(top):
        cx, cy = x0 + (i % 2) * 118, 105 + (i // 2) * 24
        out.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{col}"/>'
                   f'<text x="{cx + 15}" y="{cy}" class="s">{escape(name)} {100 * size / total:.1f}%</text>')
    out.append('</svg>')
    return "\n".join(out)


if __name__ == "__main__":
    login, path = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(card(login, fetch(login)))
