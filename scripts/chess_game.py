"""Community chess game for the profile README.

Anyone opens an issue titled ``chess|move|e2e4``; the workflow runs this script,
which plays the move, redraws the board and rewrites the README section.

Usage:
  python scripts/chess_game.py move <uci> <github-login> <issue-number>
  python scripts/chess_game.py render
Writes the reply for the issue to chess/reply.md.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

import chess
import chess.svg

REPO = "kendramoss/kendramoss"
ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "chess" / "game.json"
BOARD_SVG = ROOT / "chess" / "board.svg"
README = ROOT / "README.md"
REPLY = ROOT / "chess" / "reply.md"
START, END = "<!--CHESS_START-->", "<!--CHESS_END-->"
UCI = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")

PIECE_NAMES = {
    chess.PAWN: "Pawn", chess.KNIGHT: "Knight", chess.BISHOP: "Bishop",
    chess.ROOK: "Rook", chess.QUEEN: "Queen", chess.KING: "King",
}


def new_game(game_no):
    return {"game": game_no, "fen": chess.STARTING_FEN, "moves": [], "last_move": None}


def load():
    if STATE.exists():
        state = json.loads(STATE.read_text(encoding="utf-8"))
    else:
        state = {"players": {}, "finished": [], **new_game(1)}
    return state


def save(state):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def move_link(uci):
    title = quote(f"chess|move|{uci}", safe="")
    body = quote("Just press **Create**, nothing to change. "
                 "Your move is played in about a minute.", safe="")
    return f"https://github.com/{REPO}/issues/new?title={title}&body={body}"


def render(state):
    board = chess.Board(state["fen"])
    last = chess.Move.from_uci(state["last_move"]) if state["last_move"] else None
    check = board.king(board.turn) if board.is_check() else None
    svg = chess.svg.board(board, lastmove=last, check=check, size=400,
                          colors={"square light": "#eef3f8", "square dark": "#7f9cbf",
                                  "square light lastmove": "#cde8b0",
                                  "square dark lastmove": "#9fc07a"})
    BOARD_SVG.write_text(svg, encoding="utf-8")

    side = "White" if board.turn == chess.WHITE else "Black"
    lines = [
        "## Play chess with me",
        "",
        "Anyone can play: pick a move below, then press **Create** on the issue that opens. "
        "The board updates in about a minute.",
        "",
        f"**Game {state['game']}** · move {board.fullmove_number} · **{side} to play**"
        + (" · check!" if board.is_check() else ""),
        "",
        f'<img src="chess/board.svg" width="400" alt="Chess board, {side} to play">',
        "",
    ]

    # Legal moves, grouped by the piece that moves.
    groups = {}
    for mv in board.legal_moves:
        if mv.promotion and mv.promotion != chess.QUEEN:
            continue  # keep the list short: promote to a queen
        groups.setdefault(mv.from_square, []).append(mv)
    lines += ["<details><summary><b>Choose a move</b></summary>", "",
              "| Piece | Moves to |", "| --- | --- |"]
    for sq in sorted(groups, key=lambda s: (board.piece_type_at(s), s)):
        piece = PIECE_NAMES[board.piece_type_at(sq)]
        targets = ", ".join(
            f"[{chess.square_name(m.to_square).upper()}]({move_link(m.uci())})"
            for m in sorted(groups[sq], key=lambda m: m.to_square))
        lines.append(f"| {piece} on {chess.square_name(sq).upper()} | {targets} |")
    lines += ["", "</details>", ""]

    if state["moves"]:
        recent = state["moves"][-5:][::-1]
        lines += ["**Last moves**", "", "| Move | Player |", "| --- | --- |"]
        lines += [f"| {m['san']} | [@{m['by']}](https://github.com/{m['by']}) |" for m in recent]
        lines.append("")

    if state["players"]:
        top = sorted(state["players"].items(), key=lambda kv: (-kv[1], kv[0].lower()))[:5]
        lines += ["**Most moves played**", "", "| Player | Moves |", "| --- | --- |"]
        lines += [f"| [@{p}](https://github.com/{p}) | {n} |" for p, n in top]
        lines.append("")

    if state["finished"]:
        g = state["finished"][-1]
        lines += [f"Last game: game {g['game']}, {g['result']} after {g['plies']} moves.", ""]

    section = START + "\n" + "\n".join(lines).rstrip() + "\n" + END
    text = README.read_text(encoding="utf-8")
    text = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: section, text, flags=re.S)
    README.write_text(text, encoding="utf-8")


def result_text(board):
    outcome = board.outcome(claim_draw=True)
    if outcome.winner is None:
        return f"draw ({outcome.termination.name.replace('_', ' ').lower()})"
    return ("White" if outcome.winner == chess.WHITE else "Black") + " won by checkmate"


def play(uci, login, issue):
    state = load()
    board = chess.Board(state["fen"])
    if not UCI.match(uci):
        REPLY.write_text(f"`{uci}` isn't a move I understand. Pick one from the list on "
                         f"[the profile](https://github.com/{REPO}).", encoding="utf-8")
        return False
    move = chess.Move.from_uci(uci)
    if move not in board.legal_moves:
        REPLY.write_text(f"`{uci}` can't be played right now (someone may have moved first). "
                         f"Pick a new move on [the profile](https://github.com/{REPO}).",
                         encoding="utf-8")
        return False

    san = board.san(move)
    board.push(move)
    state["moves"].append({"san": san, "uci": uci, "by": login, "issue": int(issue)})
    state["players"][login] = state["players"].get(login, 0) + 1
    state["fen"] = board.fen()
    state["last_move"] = uci
    reply = f"Played **{san}**. Thanks @{login}! [Back to the board](https://github.com/{REPO})"

    if board.outcome(claim_draw=True):
        res = result_text(board)
        state["finished"].append({"game": state["game"], "result": res, "plies": len(state["moves"])})
        reply += f"\n\nThat ended game {state['game']}: {res}. A new game has started."
        state.update(new_game(state["game"] + 1))

    save(state)
    render(state)
    REPLY.write_text(reply, encoding="utf-8")
    return True


if __name__ == "__main__":
    if sys.argv[1] == "render":
        s = load()
        save(s)
        render(s)
    elif sys.argv[1] == "move":
        sys.exit(0 if play(sys.argv[2].strip().lower(), sys.argv[3], sys.argv[4]) else 3)
