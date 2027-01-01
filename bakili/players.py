"""Players. Anything with a .name and .choose(game, moves) -> move can sit at the table."""
import json
import random
import re
import shlex
import subprocess

from .board import BOARD


class RandomPlayer:
    """Plays any legal move. The baseline everybody should beat."""

    def __init__(self, seed=0, name="random"):
        self.name, self.rng = name, random.Random(seed)

    def choose(self, game, moves):
        return self.rng.choice(moves)


class Merchant:
    """Tacir: a simple rule-based trader. Buys, completes colour groups, keeps a reserve."""

    def __init__(self, seed=0, name="merchant", reserve=200):
        self.name, self.reserve = name, reserve

    def choose(self, game, moves):
        if game.name != "bakili":
            return Material().choose(game, moves)
        p = game.turn
        cash = game.players[p]["cash"]
        if "accept" in moves:
            buyer, tile, price = game.offer
            group = game.group(tile)
            completes = sum(game.owner.get(t) == buyer for t in group) == len(group) - 1
            ours = sum(game.owner.get(t) == p for t in group)
            fair = BOARD[tile]["price"] * (2.5 if completes else 1.5 if ours == 1 else 2)
            return "accept" if price >= fair else "reject"
        if "buy" in moves:
            return "buy" if cash - BOARD[game.players[p]["pos"]]["price"] >= 50 else "pass"
        if "card" in moves:
            return "card"
        if "bail" in moves and game.round < 25 and cash > self.reserve:
            return "bail"
        builds = [m for m in moves if m.startswith("build:")]
        if builds and cash > self.reserve + 200:
            return max(builds, key=lambda m: int(m.split(":")[1]))
        for m in moves:
            if m.startswith("offer:"):
                _, tile, price = m.split(":")
                group = game.group(int(tile))
                if (sum(game.owner.get(t) == p for t in group) == len(group) - 1
                        and int(price) >= BOARD[int(tile)]["price"] * 3 and cash - int(price) > self.reserve):
                    return m
        redeems = [m for m in moves if m.startswith("redeem:")]
        if redeems and cash > self.reserve + 300:
            return redeems[0]
        return "roll"


class Material:
    """Two-ply chess player that only counts pieces."""
    VALUE = {"p": 1, "n": 3, "b": 3, "r": 5, "q": 9, "k": 0}

    def __init__(self, seed=0, name="material"):
        self.name, self.rng = name, random.Random(seed)

    def count(self, game, white):
        return sum(self.VALUE[c.lower()] * (1 if c.isupper() == white else -1) for c in game.b if c)

    def choose(self, game, moves):
        from .chess import nm
        white, best, top = game.white, [], None
        for m in list(game._legal()):
            saved = game._make(*m)
            worst = None
            for reply in list(game._legal()):
                inner = game._make(*reply)
                score = self.count(game, white)
                game._unmake(inner)
                worst = score if worst is None else min(worst, score)
            if worst is None:  # no replies: mate or stalemate
                worst = 1000 if game.in_check(game.white) else 0
            game._unmake(saved)
            if top is None or worst > top:
                best, top = [], worst
            if worst == top:
                best.append(nm(m[0]) + nm(m[1]) + m[2])
        return self.rng.choice(best)


class Human:
    def __init__(self, seed=0, name="human"):
        self.name = name

    def choose(self, game, moves):
        print("\n" + "\n".join(game.log[-6:]))
        print("Moves:", " ".join(moves))
        while True:
            move = input(f"{self.name} > ").strip()
            if move in moves:
                return move
            print("Not a legal move.")


PROMPT = """You are playing {game}. Win the game.
{rules}
Position (JSON):
{view}

Legal moves:
{moves}

Think if you need to, then finish with one line: MOVE: <one legal move, copied exactly>"""

RULES = {
    "bakili": ("You are player `you`. Tiles are numbered 0-39. Buy deeds, complete colour groups (rent doubles), build "
               "houses (5 = villa), bankrupt the others. At the round limit the highest net worth wins. "
               "offer:TILE:PRICE asks the owner to sell you that tile."),
    "chess": "Standard chess, UCI notation.",
}


class CommandPlayer:
    """Any AI with a command line. The prompt goes to stdin, the move is read from stdout."""

    def __init__(self, command, seed=0, name=None, timeout=180):
        self.command = shlex.split(command)
        self.name = name or self.command[0]
        self.timeout, self.rng = timeout, random.Random(seed)
        self.asked = self.fumbles = 0

    def prompt(self, game, moves):
        return PROMPT.format(game=game.name, rules=RULES[game.name], moves=" ".join(moves),
                             view=json.dumps(game.view(), ensure_ascii=False))

    @staticmethod
    def read(text, moves):
        for found in reversed(re.findall(r"MOVE:\s*`?([\w:]+)", text)):
            if found in moves:
                return found
        last = text.strip().splitlines()[-1].strip(" `.*") if text.strip() else ""
        return last if last in moves else None

    def choose(self, game, moves):
        if len(moves) == 1:
            return moves[0]
        self.asked += 1
        text = self.prompt(game, moves)
        for _ in range(2):
            try:
                out = subprocess.run(self.command, input=text, capture_output=True, text=True, timeout=self.timeout)
                move = self.read(out.stdout, moves)
            except subprocess.TimeoutExpired:
                move = None
            if move:
                return move
            text += "\n\nYour last answer had no legal move. Answer with the MOVE line only."
        self.fumbles += 1  # two bad answers: a random move is played and counted
        return self.rng.choice(moves)


BUILT_IN = {"random": RandomPlayer, "merchant": Merchant, "material": Material, "human": Human}


def make_player(spec, seed=0):
    """"merchant", "codex=codex exec -" or "claude=claude -p"."""
    if spec in BUILT_IN:
        return BUILT_IN[spec](seed=seed)
    name, eq, command = spec.partition("=")
    if not eq or not command:
        raise ValueError(f"unknown player {spec!r}: use {', '.join(BUILT_IN)} or NAME=COMMAND")
    return CommandPlayer(command, seed=seed, name=name)
