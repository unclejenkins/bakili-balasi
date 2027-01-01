"""Run games and keep the score."""
from .chess import Chess
from .game import Bakili

GAMES = {"bakili": Bakili, "chess": Chess}


def snapshot(game, move, who):
    frame = {"move": move, "by": who, "log": game.log[-6:], "turn": game.turn}
    if game.name == "chess":
        frame["fen"] = game.fen()
    else:
        frame.update(round=game.round, dice=list(game.dice),
                     players=[{"cash": x["cash"], "pos": x["pos"], "jail": x["jail"], "out": x["out"],
                               "worth": game.worth(i)} for i, x in enumerate(game.players)],
                     deeds={str(t): [o, game.houses.get(t, 0), t in game.pledged] for t, o in game.owner.items()})
    return frame


def play(game, players, record=None, watch=False):
    shown = 0
    while not game.over:
        who, moves = game.turn, game.legal()
        move = players[who].choose(game, moves)
        game.play(move)
        if record is not None:
            record.append(snapshot(game, move, who))
        if watch:
            for line in game.log[shown:]:
                print(line)
            shown = len(game.log)
    return game.winner


def match(kind, make, count, games=10, seed=0, max_rounds=None, watch=False):
    """Play several games, rotating seats so nobody always moves first. Returns (score, last replay)."""
    score = {"wins": [0] * count, "draws": 0, "rounds": []}
    players = [make(i) for i in range(count)]
    record = []
    for n in range(games):
        order = [(n + k) % count for k in range(count)]
        extra = {"max_rounds": max_rounds} if max_rounds else {}
        game = GAMES[kind](players=count, seed=seed + n, **extra)
        record = []
        winner = play(game, [players[i] for i in order], record, watch)
        if winner is None:
            score["draws"] += 1
        else:
            score["wins"][order[winner]] += 1
        score["rounds"].append(game.round)
        replay = {"game": kind, "seed": seed + n, "players": [players[i].name for i in order],
                  "winner": winner, "frames": record}
    score["players"] = players
    return score, replay
