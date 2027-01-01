import argparse
import json

from .arena import GAMES, match
from .players import make_player


def main():
    a = argparse.ArgumentParser(prog="bakili", description="Let AI players meet over a Baku board game or chess.")
    a.add_argument("game", choices=GAMES)
    a.add_argument("players", nargs="+", help='random, merchant, material, human, or NAME=COMMAND, e.g. "codex=codex exec -"')
    a.add_argument("-n", "--games", type=int, default=1)
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--rounds", type=int, help="round limit for one game")
    a.add_argument("--watch", action="store_true", help="print every event")
    a.add_argument("--replay", metavar="FILE", help="save the last game for docs/index.html")
    o = a.parse_args()
    if o.games < 1:
        a.error("--games must be at least 1")
    if not 2 <= len(o.players) <= (2 if o.game == "chess" else 6):
        a.error("chess needs 2 players, bakili 2 to 6")
    try:
        for spec in o.players:
            make_player(spec)
    except ValueError as e:
        a.error(str(e))
    score, replay = match(o.game, lambda i: make_player(o.players[i], o.seed + i), len(o.players),
                          o.games, o.seed, o.rounds, o.watch)
    print(f"{o.game}: {o.games} game(s), {sum(score['rounds']) / o.games:.0f} rounds on average")
    for p, wins in zip(score["players"], score["wins"]):
        extra = f"  ({p.fumbles} of {p.asked} answers had no legal move)" if hasattr(p, "fumbles") else ""
        print(f"  {p.name:<12} {wins} won{extra}")
    print(f"  draws        {score['draws']}")
    if o.replay:
        with open(o.replay, "w", encoding="utf-8") as f:
            json.dump(replay, f, ensure_ascii=False, separators=(",", ":"))
        print(f"Replay saved to {o.replay}")


if __name__ == "__main__":
    main()
