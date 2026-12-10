"""Refresh the Monkeytype and chess.com sections of the README.

Usage: python scripts/fun_stats.py <monkeytype-name> <chess.com-name>
A section is left as it was if its site can't be reached.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
UA = {"User-Agent": "kendramoss-profile-readme (github.com/kendramoss)"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return json.load(r)


def best(entries):
    return max(entries, key=lambda e: e["wpm"]) if entries else None


def typing_section(name):
    u = get(f"https://api.monkeytype.com/users/{name}/profile")["data"]
    pbs = u.get("personalBests", {}).get("time", {})
    rows = []
    for secs in ("15", "30", "60", "120"):
        b = best(pbs.get(secs, []))
        if b:
            rows.append(f"| {secs} seconds | **{round(b['wpm'])} wpm** | {round(b['acc'])}% |")
    ts = u.get("typingStats", {})
    hours = ts.get("timeTyping", 0) / 3600
    lines = ["## Typing", "",
             f"I do [Monkeytype](https://monkeytype.com/profile/{name}). My best scores:", "",
             "| Test | Speed | Accuracy |", "| --- | --- | --- |", *rows, "",
             f"{ts.get('completedTests', 0):,} tests finished · {hours:.1f} hours of typing"]
    return "\n".join(lines)


def chess_section(name):
    s = get(f"https://api.chess.com/pub/player/{name}/stats")
    parts = []
    for key, label in (("chess_rapid", "Rapid"), ("chess_blitz", "Blitz"),
                       ("chess_bullet", "Bullet"), ("chess_daily", "Daily")):
        if key in s and "last" in s[key]:
            parts.append(f"{label} **{s[key]['last']['rating']}**")
    puzzles = s.get("tactics", {}).get("highest", {}).get("rating")
    if puzzles:
        parts.append(f"Puzzles best **{puzzles}**")
    return (f"My own rating on [chess.com](https://www.chess.com/member/{name}) "
            f"(still learning): " + " · ".join(parts))


def replace(text, tag, body):
    start, end = f"<!--{tag}_START-->", f"<!--{tag}_END-->"
    return re.sub(re.escape(start) + ".*?" + re.escape(end),
                  lambda _: f"{start}\n{body}\n{end}", text, flags=re.S)


if __name__ == "__main__":
    mt, cc = sys.argv[1], sys.argv[2]
    text = README.read_text(encoding="utf-8")
    for tag, fn, arg in (("TYPING", typing_section, mt), ("CHESSCOM", chess_section, cc)):
        try:
            text = replace(text, tag, fn(arg))
        except Exception as e:  # keep the last good version
            print(f"{tag}: skipped ({e})")
    README.write_text(text, encoding="utf-8")
