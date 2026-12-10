"""Draw the picture cards for the profile README.

Usage: see the bottom of this file.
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

# (name, status, accent, icon, description, tags). The first one is the featured card.
# Autonomous Lab (LAB below) gets its own wide card.
PROJECTS = [
    ("Unde Labs", "Google Cloud Top Finalist", GREEN, "unde",
     "Predicts the CBP country of origin for a manufactured product from past rulings, "
     "then plans the production moves that reach a target origin.",
     ["Go", "TypeScript", "Python", "Google Cloud"]),
    ("EvidenceTune", "Done", BLUE, "evidencetune",
     "Teaches Tiny Aya to update, keep or clarify an answer when corrected, based on evidence.",
     ["Python", "Tiny Aya"]),
    ("Faultline", "In progress", BLUE, "faultline",
     "Evidence-first replay for agent-assisted regressions.",
     ["Go", "TypeScript"]),
]

# One project in two repos: each part gets half of the wide card.
LAB = ("Autonomous Lab", "Works", TEAL, "One project, two builds: a robot arm and a mecanum car.", [
    ("Robot arm", "arm", "6-DOF arm with inverse kinematics, HuskyLens and Favoriot.",
     ["C++", "Python", "HuskyLens"]),
    ("Mecanum car", "car", "Mecanum car control with a state machine and an IoT gateway.",
     ["C++", "Arduino", "IoT"]),
])

# White line drawings inside a 64x64 tile.
ICONS = {
    "globe": '<circle cx="32" cy="32" r="17"/><ellipse cx="32" cy="32" rx="7" ry="17"/>'
             '<path d="M15 32h34M18 23h28M18 41h28"/>',
    "lens": '<rect x="14" y="12" width="26" height="34" rx="3"/><path d="M20 21h14M20 28h10"/>'
            '<circle cx="38" cy="38" r="8"/><path d="M44 44l7 7"/>',
    "arm": '<path d="M14 52h22"/><path d="M25 52V44"/><path d="M25 44L33 26L47 22"/>'
           '<circle cx="25" cy="44" r="3"/><circle cx="33" cy="26" r="3"/>'
           '<path d="M47 22l4-5M47 22l5 3"/>',
    "car": '<rect x="18" y="16" width="28" height="32" rx="4"/>'
           '<rect x="10" y="14" width="7" height="14" rx="2"/><rect x="47" y="14" width="7" height="14" rx="2"/>'
           '<rect x="10" y="36" width="7" height="14" rx="2"/><rect x="47" y="36" width="7" height="14" rx="2"/>'
           '<path d="M11 18l5 6M11 40l5 6M48 24l5-6M48 46l5-6"/>',
    "replay": '<path d="M46 32a14 14 0 1 1-4.1-9.9"/><path d="M43 14v9h-9"/><path d="M28 25v14l11-7z"/>',
}


# Each project's own logo, drawn in a 64x64 box (copied from the project repos).
LOGOS = {
    "unde": '<path fill="#13213a" d="M30 30 V4 A26 26 0 0 0 4 30 Z"/>'
            '<rect fill="#566e9f" x="34" y="4" width="26" height="26"/>'
            '<circle fill="#566e9f" cx="17" cy="47" r="13"/>'
            '<path fill="#13213a" d="M34 34 H60 A26 26 0 0 1 34 60 Z"/>',
    "evidencetune": '<path fill="#0b55b8" d="M30 30 V4 A26 26 0 0 0 4 30 Z"/>'
                    '<circle fill="#7d9fd4" cx="47" cy="17" r="9"/>'
                    '<rect fill="#0b55b8" x="4" y="34" width="26" height="26"/>'
                    '<path fill="#0b55b8" d="M34 34 H60 A26 26 0 0 1 34 60 Z"/>',
    # FaultLine: a rounded square turned 45 degrees with a grey line through it.
    "faultline": '<g transform="translate(32 32) rotate(45)">'
                 '<rect x="-18" y="-18" width="36" height="36" rx="9" fill="none" stroke="#333" stroke-width="2.6"/>'
                 '<rect x="-1.3" y="-21.9" width="2.6" height="43.7" fill="#777" '
                 'transform="translate(-2.6 -2.6) rotate(18)"/></g>',
}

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


def icon_tile(x, y, colour, icon, size=64):
    k = size / 64
    if icon in LOGOS:
        # Logos keep their own colours, on a light tile.
        inner = 0.68 * size
        return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{14 * k:.0f}" '
                f'fill="#f3f6fa" stroke="#d0d7de"/>'
                f'<g transform="translate({x + (size - inner) / 2:.1f} {y + (size - inner) / 2:.1f}) '
                f'scale({inner / 64:.3f})">{LOGOS[icon]}</g>')
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{14 * k:.0f}" fill="{colour}"/>'
            f'<g transform="translate({x} {y}) scale({k})" fill="none" stroke="#fff" stroke-width="2.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>')


def pill(x_right, y, text, colour, size=12):
    w = 18 + 0.62 * size * len(text)
    return (f'<rect x="{x_right - w:.0f}" y="{y}" width="{w:.0f}" height="{size + 12}" rx="{(size + 12) / 2:.0f}" fill="{colour}"/>'
            f'<text x="{x_right - w / 2:.0f}" y="{y + size + 4}" text-anchor="middle" '
            f'style="font-size:{size}px;font-weight:700;fill:#fff">{escape(text)}</text>')


def tags(x, y, names):
    out = []
    for n in names:
        w = 16 + 6.8 * len(n)
        out.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="22" rx="6" fill="#eef3f8"/>'
                   f'<text x="{x + w / 2:.0f}" y="{y + 15}" text-anchor="middle" '
                   f'style="font-size:12px;fill:#3d4b5c">{escape(n)}</text>')
        x += w + 8
    return "".join(out)


def award_panel(x, y, w, h, colour):
    """Award block for the featured card: trophy, 'Top Finalist', 'Google Cloud'."""
    cx = x + w / 2
    trophy = ('<path d="M12 8h16v8a8 8 0 0 1-16 0z"/><path d="M12 11H8a4 4 0 0 0 4 6"/>'
              '<path d="M28 11h4a4 4 0 0 1-4 6"/><path d="M20 24v6"/><path d="M14 32h12"/>')
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#e9f9f1" stroke="#b7ebd2"/>'
            f'<g transform="translate({cx - 24:.0f} {y + 22}) scale(1.2)" fill="none" stroke="#1f9d63" '
            f'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">{trophy}</g>'
            f'<text x="{cx:.0f}" y="{y + 100}" text-anchor="middle" '
            f'style="font-size:22px;font-weight:800;fill:#146c45">Top Finalist</text>'
            f'<text x="{cx:.0f}" y="{y + 124}" text-anchor="middle" '
            f'style="font-size:14px;font-weight:600;fill:#1f9d63">Google Cloud</text>')


def project_card(name, status, colour, icon, desc, tag_names, featured=False):
    if featured:
        # Icon on the left, text in the middle, the award on the right.
        w, h, x = 820, 230, 160
        body = [award_panel(w - 230, 24, 206, h - 48, colour),
                icon_tile(34, 34, colour, icon, 104),
                f'<text x="{x}" y="64" style="font-size:30px;font-weight:700;fill:{INK}">{escape(name)}</text>']
        lines, y0, size = textwrap.wrap(desc, 54)[:3], 98, 15.5
        tag_x = x
    else:
        w, h = 400, 200
        body = [pill(w - 24, 26, status, colour, 11),
                icon_tile(28, 26, colour, icon, 64),
                f'<text x="110" y="66" style="font-size:21px;font-weight:700;fill:{INK}">{escape(name)}</text>']
        lines, y0, size = textwrap.wrap(desc, 50)[:2], 112, 13.5
        tag_x = 28
    for i, line in enumerate(lines):
        body.append(f'<text x="{tag_x}" y="{y0 + i * (size + 8):.0f}" '
                    f'style="font-size:{size}px;fill:#3d4b5c">{escape(line)}</text>')
    body.append(tags(tag_x, h - 46, tag_names))
    return frame(w, h, f"{name}: {desc}", "\n".join(body))


def lab_card(name, status, colour, desc, parts):
    """Wide card for a project made of several builds, one panel per build."""
    w, h = 820, 300
    body = [pill(w - 24, 26, status, colour, 13),
            f'<text x="34" y="52" style="font-size:28px;font-weight:700;fill:{INK}">{escape(name)}</text>',
            f'<text x="34" y="82" style="font-size:15.5px;fill:#3d4b5c">{escape(desc)}</text>']
    pw, py, ph = (w - 34 * 2 - 16) / 2, 104, h - 104 - 24
    for i, (pname, icon, pdesc, ptags) in enumerate(parts):
        px = 34 + i * (pw + 16)
        body.append(f'<rect x="{px:.0f}" y="{py}" width="{pw:.0f}" height="{ph}" rx="10" '
                    f'fill="#f8fafc" stroke="#d0d7de"/>')
        body.append(icon_tile(px + 20, py + 20, colour, icon, 52))
        body.append(f'<text x="{px + 88:.0f}" y="{py + 53}" '
                    f'style="font-size:19px;font-weight:700;fill:{INK}">{escape(pname)}</text>')
        for j, line in enumerate(textwrap.wrap(pdesc, 46)[:2]):
            body.append(f'<text x="{px + 20:.0f}" y="{py + 98 + j * 20}" '
                        f'style="font-size:13.5px;fill:#3d4b5c">{escape(line)}</text>')
        body.append(tags(px + 20, py + ph - 40, ptags))
    return frame(w, h, f"{name}: {desc}", "\n".join(body))


def keep_last(out, fname):
    try:
        with urllib.request.urlopen(LAST_RUN + fname, timeout=20) as r:
            (out / fname).write_bytes(r.read())
        print(f"{fname}: kept the last version")
    except Exception as e:
        print(f"{fname}: no card ({e})")


if __name__ == "__main__":
    # projects <dir>: the project cards (committed to the repo, redraw by hand)
    # live <dir> <monkeytype-name> <chess.com-name>: typing and chess (nightly job)
    mode, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if mode == "projects":
        for i, p in enumerate(PROJECTS, 1):
            (out / f"project-{i}.svg").write_text(project_card(*p, featured=(i == 1)), encoding="utf-8")
        (out / "autonomous-lab.svg").write_text(lab_card(*LAB), encoding="utf-8")
    elif mode == "live":
        for fname, fn, arg in (("typing.svg", typing_card, sys.argv[3]),
                               ("chess.svg", chess_card, sys.argv[4])):
            try:
                (out / fname).write_text(fn(arg), encoding="utf-8")
            except Exception as e:
                print(f"{fname}: fetch failed ({e})")
                keep_last(out, fname)
