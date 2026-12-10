"""Draw the picture cards for the profile README.

Usage: python scripts/cards.py <out-dir> <monkeytype-name> <chess.com-name>
Writes typing.svg, chess.svg and project-<n>.svg. If a site can't be
reached, the card from the last run is kept.
"""
import json
import sys
import textwrap
import urllib.request
from html import escape
from pathlib import Path

UA = {"User-Agent": "kendramoss-profile-readme (github.com/kendramoss)"}
LAST_RUN = "https://raw.githubusercontent.com/kendramoss/kendramoss/output/"
BLUE, GREEN, TEAL, INK, MUTED = "#2f6fd6", "#3ccf8e", "#2aa6b8", "#24292f", "#57606a"

PROJECTS = [
    ("Unde Labs", "Google Cloud Top Finalist", GREEN,
     "Predicts the CBP country of origin from past rulings and plans production moves."),
    ("EvidenceTune", "Done", BLUE,
     "Teaches Tiny Aya to update, keep or clarify an answer when corrected, based on evidence."),
    ("Robot arm", "Works", TEAL,
     "6-DOF arm with inverse kinematics, HuskyLens and Favoriot."),
    ("Mecanum base", "Works", TEAL,
     "Mecanum base control with a state machine and an IoT gateway."),
    ("Faultline", "In progress", BLUE,
     "Evidence-first replay for agent-assisted regressions."),
]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return json.load(r)


def frame(w, h, label, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}">',
        f'<style>text{{font-family:"Segoe UI",Ubuntu,Helvetica,Arial,sans-serif;fill:{INK}}}'
        f'.t{{font-size:17px;font-weight:600;fill:{BLUE}}}.big{{font-size:34px;font-weight:700}}'
        f'.u{{font-size:13px;fill:{MUTED}}}.s{{font-size:12px;fill:{MUTED}}}'
        f'.d{{font-size:13px}}.pill{{font-size:11px;font-weight:700;fill:#fff}}</style>',
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="#fff" stroke="#d0d7de"/>',
        body, "</svg>"])


def number_card(title, items, footer, label):
    """items: [(big number, small caption)], laid out in equal columns."""
    w, h = 400, 165
    col = (w - 50) / len(items)
    body = [f'<text x="25" y="35" class="t">{escape(title)}</text>']
    for i, (big, cap) in enumerate(items):
        x = 25 + i * col
        body.append(f'<text x="{x:.0f}" y="88" class="big">{escape(str(big))}</text>'
                    f'<text x="{x:.0f}" y="110" class="u">{escape(cap)}</text>')
    body.append(f'<text x="25" y="145" class="s">{escape(footer)}</text>')
    return frame(w, h, label, "\n".join(body))


def typing_card(name):
    u = get(f"https://api.monkeytype.com/users/{name}/profile")["data"]
    pbs = u.get("personalBests", {}).get("time", {})
    items = []
    for secs in ("15", "30", "60"):
        if pbs.get(secs):
            b = max(pbs[secs], key=lambda e: e["wpm"])
            items.append((round(b["wpm"]), f"wpm · {secs}s · {round(b['acc'])}%"))
    ts = u.get("typingStats", {})
    footer = f"{ts.get('completedTests', 0):,} tests · {ts.get('timeTyping', 0) / 3600:.1f} hours of typing"
    return number_card("Typing on Monkeytype", items, footer, "Monkeytype best scores")


def chess_card(name):
    s = get(f"https://api.chess.com/pub/player/{name}/stats")
    items = [(s[k]["last"]["rating"], label) for k, label in
             (("chess_rapid", "Rapid"), ("chess_blitz", "Blitz")) if "last" in s.get(k, {})]
    puzzles = s.get("tactics", {}).get("highest", {}).get("rating")
    if puzzles:
        items.append((puzzles, "Puzzles best"))
    return number_card("Chess on chess.com", items, "Still learning", "chess.com ratings")


def project_card(name, status, colour, desc):
    w, h = 400, 120
    pill_w = 14 + 6.6 * len(status)
    lines = textwrap.wrap(desc, 58)[:3]
    body = [f'<text x="25" y="36" class="t">{escape(name)}</text>',
            f'<rect x="{w - 25 - pill_w:.0f}" y="20" width="{pill_w:.0f}" height="22" rx="11" fill="{colour}"/>',
            f'<text x="{w - 25 - pill_w / 2:.0f}" y="35" class="pill" text-anchor="middle">{escape(status)}</text>']
    body += [f'<text x="25" y="{66 + i * 19}" class="d">{escape(l)}</text>' for i, l in enumerate(lines)]
    return frame(w, h, f"{name}: {desc}", "\n".join(body))


def keep_last(out, fname):
    try:
        with urllib.request.urlopen(LAST_RUN + fname, timeout=20) as r:
            (out / fname).write_bytes(r.read())
        print(f"{fname}: kept the last version")
    except Exception as e:
        print(f"{fname}: no card ({e})")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for fname, fn, arg in (("typing.svg", typing_card, sys.argv[2]),
                           ("chess.svg", chess_card, sys.argv[3])):
        try:
            (out / fname).write_text(fn(arg), encoding="utf-8")
        except Exception as e:
            print(f"{fname}: fetch failed ({e})")
            keep_last(out, fname)
    for i, p in enumerate(PROJECTS, 1):
        (out / f"project-{i}.svg").write_text(project_card(*p), encoding="utf-8")
