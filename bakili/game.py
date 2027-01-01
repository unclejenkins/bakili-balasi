"""Rules of Bakılı Balası. Pure state machine: no input, no printing, seeded dice.

Every game in the arena offers the same small interface:
    game.turn      index of the player who must act now
    game.over      True when finished
    game.winner    index of the winner, or None for a draw
    game.legal()   list of legal moves, as strings
    game.play(m)   apply one of them
    game.view()    JSON-friendly description of the position
"""
import random

from .board import (BAIL, BOARD, CASH, CHANCE, FUND, GO_TO_JAIL, GROUPS, JAIL, SALARY, rent)

OFFER_RATES = (1, 1.5, 2, 3)


class Bakili:
    name = "bakili"

    def __init__(self, players=2, seed=0, max_rounds=100):
        if not 2 <= players <= 6:
            raise ValueError("2 to 6 players")
        self.rng = random.Random(seed)
        self.seed, self.max_rounds = seed, max_rounds
        self.players = [{"cash": CASH, "pos": 0, "jail": 0, "free": 0, "out": False} for _ in range(players)]
        self.owner, self.houses, self.pledged = {}, {}, set()
        self.decks = {"chance": self._shuffled(CHANCE), "fund": self._shuffled(FUND)}
        self.current = self.turn = 0
        self.phase, self.round, self.doubles = "roll", 1, 0
        self.offer, self.offered = None, False
        self.over, self.winner = False, None
        self.dice, self.log = (0, 0), []

    def _shuffled(self, cards):
        cards = list(cards)
        self.rng.shuffle(cards)
        return cards

    # ---- helpers ---------------------------------------------------------
    def group(self, tile):
        g = BOARD[tile]["group"]
        return [i for i, t in enumerate(BOARD) if t.get("group") == g]

    def owned(self, p):
        return sorted(t for t, o in self.owner.items() if o == p)

    def full_set(self, tile):
        p = self.owner.get(tile)
        return p is not None and all(self.owner.get(t) == p for t in self.group(tile))

    def worth(self, p):
        total = self.players[p]["cash"]
        for t in self.owned(p):
            price = BOARD[t]["price"]
            total += price // 2 if t in self.pledged else price
            total += self.houses.get(t, 0) * GROUPS.get(BOARD[t]["group"], 0)
        return total

    def rent_for(self, tile, roll):
        t, p = BOARD[tile], self.owner[tile]
        if tile in self.pledged:
            return 0
        same = sum(self.owner.get(x) == p for x in self.group(tile))
        if t["kind"] == "station":
            return 25 * 2 ** (same - 1)
        if t["kind"] == "utility":
            return roll * (10 if same == 2 else 4)
        return rent(t, self.houses.get(tile, 0), self.full_set(tile))

    def say(self, text):
        self.log.append(text)

    # ---- moves -----------------------------------------------------------
    def legal(self):
        if self.over:
            return []
        if self.phase == "answer":
            return ["accept", "reject"]
        if self.phase == "buy":
            return ["buy", "pass"]
        me, p = self.players[self.turn], self.turn
        moves = ["roll"]
        if me["jail"]:
            if me["cash"] >= BAIL:
                moves.append("bail")
            if me["free"]:
                moves.append("card")
        for t in self.owned(p):
            if t in self.pledged:
                if me["cash"] >= self._redeem_price(t):
                    moves.append(f"redeem:{t}")
            elif self._can_build(t):
                moves.append(f"build:{t}")
        if not self.offered:
            for t, o in sorted(self.owner.items()):
                if o != p and not any(self.houses.get(x) for x in self.group(t)):
                    for rate in OFFER_RATES:
                        price = int(BOARD[t]["price"] * rate)
                        if price <= me["cash"]:
                            moves.append(f"offer:{t}:{price}")
        return moves

    def _redeem_price(self, t):
        return BOARD[t]["price"] * 55 // 100

    def _can_build(self, t):
        if BOARD[t]["kind"] != "street" or not self.full_set(t):
            return False
        group = self.group(t)
        n = self.houses.get(t, 0)
        return (n < 5 and not any(x in self.pledged for x in group)
                and n == min(self.houses.get(x, 0) for x in group)
                and self.players[self.owner[t]]["cash"] >= GROUPS[BOARD[t]["group"]])

    def play(self, move):
        if move not in self.legal():
            raise ValueError(f"illegal move: {move}")
        p, me = self.turn, self.players[self.turn]
        verb, *args = move.split(":")
        if verb == "roll":
            self._roll()
        elif verb == "bail":
            me["cash"] -= BAIL
            me["jail"] = 0
            self.say(f"P{p} pays {BAIL} and leaves jail")
        elif verb == "card":
            me["free"] -= 1
            me["jail"] = 0
            self.say(f"P{p} uses the dayday card and leaves jail")
        elif verb == "build":
            t = int(args[0])
            me["cash"] -= GROUPS[BOARD[t]["group"]]
            self.houses[t] = self.houses.get(t, 0) + 1
            self.say(f"P{p} builds on {BOARD[t]['name']} ({self.houses[t]})")
        elif verb == "redeem":
            t = int(args[0])
            me["cash"] -= self._redeem_price(t)
            self.pledged.discard(t)
            self.say(f"P{p} redeems {BOARD[t]['name']}")
        elif verb == "offer":
            t, price = int(args[0]), int(args[1])
            self.offer, self.offered = (p, t, price), True
            self.turn, self.phase = self.owner[t], "answer"
            self.say(f"P{p} offers P{self.turn} {price} for {BOARD[t]['name']}")
        elif verb in ("accept", "reject"):
            buyer, t, price = self.offer
            if verb == "accept":
                self.players[buyer]["cash"] -= price
                me["cash"] += price
                self.owner[t] = buyer
            self.say(f"P{p} {verb}s")
            self.offer, self.turn, self.phase = None, buyer, "roll"
        elif verb == "buy":
            t = me["pos"]
            me["cash"] -= BOARD[t]["price"]
            self.owner[t] = p
            self.say(f"P{p} buys {BOARD[t]['name']}")
            self._finish()
        elif verb == "pass":
            self.say(f"P{p} passes on {BOARD[me['pos']]['name']}")
            self._finish()

    def _roll(self):
        p, me = self.turn, self.players[self.turn]
        a, b = self.rng.randint(1, 6), self.rng.randint(1, 6)
        self.dice = (a, b)
        self.say(f"P{p} rolls {a}+{b}")
        if me["jail"]:
            if a == b:
                me["jail"] = 0
            else:
                me["jail"] -= 1
                if me["jail"]:
                    return self._next()
                self._pay(p, BAIL)  # third failed roll: the bail is no longer optional
                if me["out"]:
                    return self._next()
            self.doubles = 0  # doubles from jail do not earn another turn
            self._move(a + b)
        else:
            self.doubles = self.doubles + 1 if a == b else 0
            if self.doubles == 3:
                self._jail(p)
                return self._next()
            self._move(a + b)

    def _move(self, steps):
        me = self.players[self.turn]
        if me["pos"] + steps >= len(BOARD):
            me["cash"] += SALARY
        me["pos"] = (me["pos"] + steps) % len(BOARD)
        self._land(steps)

    def _land(self, roll):
        p, me = self.turn, self.players[self.turn]
        tile, t = me["pos"], BOARD[me["pos"]]
        kind = t["kind"]
        self.say(f"P{p} lands on {t['name']}")
        if "price" in t:
            owner = self.owner.get(tile)
            if owner is None:
                if me["cash"] >= t["price"]:
                    self.phase = "buy"
                    return
            elif owner != p:
                due = self.rent_for(tile, roll)
                if due:
                    self.say(f"P{p} owes P{owner} {due}")
                    self._pay(p, due, owner)
        elif kind == "tax":
            self._pay(p, t["amount"])
        elif kind == "go_to_jail":
            self._jail(p)
        elif kind in self.decks:
            if self._draw(kind):
                return
        self._finish()

    def _draw(self, kind):
        """Returns True if the card moved the player, so the landing goes on elsewhere."""
        p, me = self.turn, self.players[self.turn]
        deck = self.decks[kind]
        card = deck.pop(0)
        deck.append(card)
        text, (effect, *args) = card
        self.say(f"P{p} draws: {text}")
        rivals = [i for i, x in enumerate(self.players) if i != p and not x["out"]]
        if effect == "cash":
            if args[0] >= 0:
                me["cash"] += args[0]
            else:
                self._pay(p, -args[0])
        elif effect == "each":
            for r in rivals:
                self._pay(r, args[0], p)
        elif effect == "repair":
            built = [self.houses.get(t, 0) for t in self.owned(p)]
            self._pay(p, sum(args[1] if n == 5 else n * args[0] for n in built))
        elif effect == "free":
            me["free"] += 1
        elif effect == "jail":
            self._jail(p)
        elif effect == "go":
            self._move((args[0] - me["pos"]) % len(BOARD))
            return True
        return False

    def _jail(self, p):
        self.players[p].update(pos=JAIL, jail=3)
        self.doubles = 0
        self.say(f"P{p} goes to jail")

    # ---- money -----------------------------------------------------------
    def _pay(self, p, amount, to=None):
        """Pay, selling houses and pledging deeds if the cash is short."""
        me = self.players[p]
        while me["cash"] < amount and self._raise_cash(p):
            pass
        paid = min(amount, me["cash"])
        me["cash"] -= paid
        if to is not None:
            self.players[to]["cash"] += paid
        if paid < amount:
            self._bankrupt(p, to)

    def _raise_cash(self, p):
        me, mine = self.players[p], self.owned(p)
        built = [t for t in mine if self.houses.get(t)]
        if built:
            t = max(built, key=lambda x: (self.houses[x], -x))  # tallest first keeps groups even
            self.houses[t] -= 1
            me["cash"] += GROUPS[BOARD[t]["group"]] // 2
            self.say(f"P{p} sells a house on {BOARD[t]['name']}")
            return True
        free = [t for t in mine if t not in self.pledged]
        if free:
            t = min(free, key=lambda x: (self.full_set(x), BOARD[x]["price"]))
            self.pledged.add(t)
            me["cash"] += BOARD[t]["price"] // 2
            self.say(f"P{p} pledges {BOARD[t]['name']}")
            return True
        return False

    def _bankrupt(self, p, to):
        self.players[p]["out"] = True
        self.say(f"P{p} is bankrupt")
        for t in self.owned(p):
            if to is None:
                del self.owner[t]
                self.pledged.discard(t)
            else:
                self.owner[t] = to
        alive = [i for i, x in enumerate(self.players) if not x["out"]]
        if len(alive) == 1:
            self.over, self.winner = True, alive[0]
            self.say(f"P{alive[0]} wins")

    # ---- turn order ------------------------------------------------------
    def _finish(self):
        me = self.players[self.current]
        if self.doubles and not me["jail"] and not me["out"]:
            self.phase, self.turn = "roll", self.current
        else:
            self._next()

    def _next(self):
        if self.over:
            return
        self.phase, self.doubles, self.offered = "roll", 0, False
        while True:
            self.current = (self.current + 1) % len(self.players)
            if self.current == 0:
                self.round += 1
            if not self.players[self.current]["out"]:
                break
        self.turn = self.current
        if self.round > self.max_rounds:
            self.over = True
            worth = [self.worth(i) if not x["out"] else -1 for i, x in enumerate(self.players)]
            best = max(worth)
            self.winner = worth.index(best) if worth.count(best) == 1 else None
            self.say(f"Round limit. Net worth: {worth}")

    def view(self):
        deeds = {str(t): {"name": BOARD[t]["name"], "group": BOARD[t]["group"], "price": BOARD[t]["price"],
                          "owner": o, "houses": self.houses.get(t, 0), "pledged": t in self.pledged}
                 for t, o in sorted(self.owner.items())}
        return {"game": self.name, "you": self.turn, "phase": self.phase, "round": self.round,
                "max_rounds": self.max_rounds, "dice": list(self.dice),
                "players": [dict(x, tile=BOARD[x["pos"]]["name"], worth=self.worth(i))
                            for i, x in enumerate(self.players)],
                "deeds": deeds, "offer": list(self.offer) if self.offer else None,
                "tile": dict(BOARD[self.players[self.turn]["pos"]]), "recent": self.log[-8:]}
