import sys
import unittest

from bakili.arena import match, play
from bakili.board import BOARD, JAIL
from bakili.chess import Chess
from bakili.game import Bakili
from bakili.players import CommandPlayer, Material, Merchant, RandomPlayer, make_player


class Rigged(Bakili):
    """A game with chosen dice."""

    def __init__(self, dice, **kw):
        super().__init__(**kw)
        rolls = iter([x for pair in dice for x in pair])
        self.rng.randint = lambda a, b: next(rolls)


class BoardGame(unittest.TestCase):
    def test_board(self):
        self.assertEqual(len(BOARD), 40)
        self.assertEqual(sum(t["kind"] == "street" for t in BOARD), 22)
        self.assertEqual(sum(t["kind"] == "station" for t in BOARD), 4)

    def test_buy_and_rent(self):
        g = Rigged([(1, 2), (1, 2)])
        g.play("roll")
        self.assertEqual(g.legal(), ["buy", "pass"])
        g.play("buy")
        self.assertEqual((g.owner[3], g.players[0]["cash"], g.turn), (0, 1440, 1))
        g.play("roll")
        self.assertEqual((g.players[1]["cash"], g.players[0]["cash"]), (1494, 1446))

    def test_full_set_doubles_rent(self):
        g = Bakili()
        g.owner = {1: 0}
        single = g.rent_for(1, 7)
        g.owner[3] = 0
        self.assertEqual(g.rent_for(1, 7), 2 * single)

    def test_build_evenly(self):
        g = Bakili()
        g.owner = {1: 0, 3: 0}
        g.play("build:1")
        self.assertNotIn("build:1", g.legal())
        self.assertIn("build:3", g.legal())

    def test_offer(self):
        g = Bakili()
        g.owner = {39: 1}
        g.play("offer:39:800")
        self.assertEqual((g.turn, g.legal()), (1, ["accept", "reject"]))
        g.play("accept")
        self.assertEqual((g.owner[39], g.turn, g.players[1]["cash"]), (0, 0, 2300))
        self.assertFalse([m for m in g.legal() if m.startswith("offer")])

    def test_doubles_roll_again_and_third_goes_to_jail(self):
        g = Rigged([(1, 1), (4, 4), (2, 2)])
        for _ in range(3):
            g.play("roll")
            self.assertEqual(len(g.legal()) > 0, True)
            if g.phase == "buy":
                g.play("pass")
        self.assertEqual((g.players[0]["pos"], g.players[0]["jail"], g.turn), (JAIL, 3, 1))

    def test_third_failed_roll_pays_bail(self):
        g = Rigged([(1, 3)])
        g.players[0].update(pos=JAIL, jail=1)
        g.play("roll")
        self.assertEqual((g.players[0]["jail"], g.players[0]["pos"], g.players[0]["cash"]), (0, 14, 1450))

    def test_debt_sells_and_bankrupts(self):
        g = Bakili()
        g.owner, g.houses = {1: 0, 3: 0}, {1: 1, 3: 1}
        g.players[0]["cash"] = 0
        g._pay(0, 40, 1)
        self.assertEqual((g.houses[1] + g.houses[3], g.players[0]["cash"]), (0, 10))
        g._pay(0, 5000, 1)
        self.assertEqual((g.over, g.winner, g.owner), (True, 1, {1: 1, 3: 1}))

    def test_random_games_stay_sane(self):
        for seed in range(150):
            count = 2 + seed % 5
            g = Bakili(players=count, seed=seed)
            players = [RandomPlayer(seed + i) for i in range(count)]
            while not g.over:
                g.play(players[g.turn].choose(g, g.legal()))
                self.assertTrue(all(p["cash"] >= 0 and 0 <= p["pos"] < 40 for p in g.players))
                self.assertFalse(any(g.players[o]["out"] for o in g.owner.values()))
                self.assertFalse(any(n and not g.full_set(t) for t, n in g.houses.items()))

    def test_same_seed_same_game(self):
        logs = []
        for _ in range(2):
            g = Bakili(seed=7)
            play(g, [Merchant(), RandomPlayer(1)])
            logs.append(g.log)
        self.assertEqual(*logs)

    def test_merchant_beats_random(self):
        score, _ = match("bakili", lambda i: [Merchant(), RandomPlayer(1)][i], 2, games=40)
        self.assertGreater(score["wins"][0], 28)


def perft(g, depth):
    if not depth:
        return 1
    n = 0
    for m in list(g._legal()):
        saved = g._make(*m)
        n += perft(g, depth - 1)
        g._unmake(saved)
    return n


class ChessRules(unittest.TestCase):
    def test_perft(self):
        """Published move counts for well known test positions."""
        for fen, counts in {
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1": (20, 400, 8902),
            "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1": (48, 2039),
            "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1": (14, 191, 2812),
            "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8": (44, 1486),
        }.items():
            for depth, n in enumerate(counts, 1):
                self.assertEqual(perft(Chess(fen=fen), depth), n, (fen, depth))

    def test_fools_mate(self):
        g = Chess()
        for m in "f2f3 e7e5 g2g4 d8h4".split():
            g.play(m)
        self.assertEqual((g.over, g.winner, g.reason), (True, 1, "checkmate"))

    def test_stalemate_and_bare_kings(self):
        self.assertEqual(Chess(fen="7k/5Q2/6K1/8/8/8/8/8 b - - 0 1").reason, "stalemate")
        self.assertEqual(Chess(fen="7k/8/6K1/8/8/8/8/8 b - - 0 1").reason, "not enough pieces")

    def test_repetition(self):
        g = Chess()
        for m in "g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1 f6g8".split():
            g.play(m)
        self.assertEqual((g.reason, g.winner), ("repetition", None))

    def test_material_beats_random(self):
        score, _ = match("chess", lambda i: [Material(), RandomPlayer(1)][i], 2, games=2, max_rounds=60)
        self.assertEqual(score["wins"][1], 0)


class Commands(unittest.TestCase):
    def test_reads_the_last_legal_move(self):
        moves = ["buy", "pass"]
        self.assertEqual(CommandPlayer.read("MOVE: buy\nno wait\nMOVE: pass", moves), "pass")
        self.assertEqual(CommandPlayer.read("pass", moves), "pass")
        self.assertIsNone(CommandPlayer.read("MOVE: steal", moves))
        self.assertIsNone(CommandPlayer.read("", moves))

    def test_external_program_plays(self):
        code = "import sys;t=sys.stdin.read();print('MOVE:',t.split('Legal moves:')[1].split()[0])"
        bot = CommandPlayer(f'{sys.executable} -c "{code}"', name="script")
        g = Bakili(seed=3, max_rounds=3)
        play(g, [bot, Merchant()])
        self.assertTrue(g.over)
        self.assertEqual(bot.fumbles, 0)

    def test_nonsense_is_counted(self):
        bot = CommandPlayer(f"{sys.executable} -c print('hello')", name="script")
        g = Bakili(seed=3)
        g.phase = "buy"
        self.assertIn(bot.choose(g, ["buy", "pass"]), ["buy", "pass"])
        self.assertEqual(bot.fumbles, 1)

    def test_specs(self):
        self.assertEqual(make_player("codex=codex exec -").command, ["codex", "exec", "-"])
        with self.assertRaises(ValueError):
            make_player("nobody")


if __name__ == "__main__":
    unittest.main()
