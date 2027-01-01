"""Rebuild docs/data.js: the board and the sample game shown on the page. Run from the repository root."""
import json

from bakili.arena import match
from bakili.board import BOARD
from bakili.players import Merchant

names = ["Aysel", "Tural", "Nigar"]
_, replay = match("bakili", lambda i: Merchant(seed=i, name=names[i]), 3, games=1, seed=4)
with open("docs/data.js", "w", encoding="utf-8") as f:
    f.write("const BOARD=" + json.dumps(BOARD, ensure_ascii=False) + ";\n")
    f.write("const SAMPLE=" + json.dumps(replay, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(len(replay["frames"]), "moves, winner", replay["winner"])
