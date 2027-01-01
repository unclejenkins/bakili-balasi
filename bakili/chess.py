"""Chess rules in plain Python, behind the same interface as the board game. Moves are UCI: e2e4, e7e8q."""

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
KNIGHT = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
DIAG = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
LINE = [(1, 0), (-1, 0), (0, 1), (0, -1)]
RIGHTS = {0: "Q", 7: "K", 4: "KQ", 56: "q", 63: "k", 60: "kq"}


def sq(name):
    return ord(name[0]) - 97 + (int(name[1]) - 1) * 8


def nm(s):
    return chr(97 + s % 8) + str(s // 8 + 1)


class Chess:
    name = "chess"

    def __init__(self, players=2, seed=0, fen=START, max_rounds=200):
        if players != 2:
            raise ValueError("chess needs 2 players")
        self.seed, self.max_rounds = seed, max_rounds
        rows, side, self.rights, ep, half, full = fen.split()
        self.b = []
        for row in reversed(rows.split("/")):
            for c in row:
                self.b += [""] * int(c) if c.isdigit() else [c]
        self.white = side == "w"
        self.ep = None if ep == "-" else sq(ep)
        self.half, self.full = int(half), int(full)
        self.moves, self.log, self.seen = [], [], {}
        self.over, self.winner, self.reason = False, None, ""
        self.rights = self.rights.replace("-", "")
        self._note()
        self._check_end()

    @property
    def turn(self):
        return 0 if self.white else 1

    @property
    def round(self):
        return self.full

    def mine(self, c, white):
        return bool(c) and c.isupper() == white

    def attacked(self, s, by_white):
        """Is square s attacked by the given side?"""
        x, y = s % 8, s // 8

        def at(dx, dy):
            i, j = x + dx, y + dy
            return self.b[j * 8 + i] if 0 <= i < 8 and 0 <= j < 8 else ""

        def is_(c, kinds):
            return self.mine(c, by_white) and c.lower() in kinds
        back = -1 if by_white else 1
        if is_(at(1, back), "p") or is_(at(-1, back), "p"):
            return True
        if any(is_(at(*d), "n") for d in KNIGHT) or any(is_(at(*d), "k") for d in DIAG + LINE):
            return True
        for dirs, kinds in ((DIAG, "bq"), (LINE, "rq")):
            for dx, dy in dirs:
                i, j = x + dx, y + dy
                while 0 <= i < 8 and 0 <= j < 8:
                    c = self.b[j * 8 + i]
                    if c:
                        if is_(c, kinds):
                            return True
                        break
                    i, j = i + dx, j + dy
        return False

    def in_check(self, white):
        return self.attacked(self.b.index("K" if white else "k"), not white)

    def _pseudo(self):
        w = self.white
        for s, c in enumerate(self.b):
            if not self.mine(c, w):
                continue
            x, y, k = s % 8, s // 8, c.lower()
            if k == "p":
                d = 1 if w else -1
                last = 7 if w else 0
                targets = []
                if not self.b[s + 8 * d]:
                    targets.append(s + 8 * d)
                    if y == (1 if w else 6) and not self.b[s + 16 * d]:
                        targets.append(s + 16 * d)
                for dx in (-1, 1):
                    if 0 <= x + dx < 8:
                        t = s + 8 * d + dx
                        if self.mine(self.b[t], not w) or t == self.ep:
                            targets.append(t)
                for t in targets:
                    for q in ("qrbn" if t // 8 == last else ("",)):
                        yield s, t, q
                continue
            dirs = {"n": KNIGHT, "b": DIAG, "r": LINE}.get(k, DIAG + LINE)
            for dx, dy in dirs:
                i, j = x + dx, y + dy
                while 0 <= i < 8 and 0 <= j < 8:
                    t = j * 8 + i
                    if self.mine(self.b[t], w):
                        break
                    yield s, t, ""
                    if self.b[t] or k in "nk":
                        break
                    i, j = i + dx, j + dy
            if k == "k" and not self.attacked(s, not w):
                for right, step, gap in (("K", 1, (1, 2)), ("Q", -1, (-1, -2, -3))):
                    if ((right if w else right.lower()) in self.rights and not any(self.b[s + g] for g in gap)
                            and not self.attacked(s + step, not w)):
                        yield s, s + 2 * step, ""

    def _make(self, s, t, q):
        c, w = self.b[s], self.white
        saved = (self.b, self.rights, self.ep, self.half, self.full, w)
        b = self.b = self.b[:]  # a copy, so move generators keep reading the old board
        take = b[t]
        b[t], b[s] = c, ""
        if c in "Pp":
            if t == self.ep:
                b[t + (-8 if w else 8)] = ""
            if q:
                b[t] = q.upper() if w else q
        if c in "Kk" and abs(t - s) == 2:
            rook, to = (s + 3, s + 1) if t > s else (s - 4, s - 1)
            b[to], b[rook] = b[rook], ""
        self.ep = (s + t) // 2 if c in "Pp" and abs(t - s) == 16 else None
        for z in (s, t):
            for r in RIGHTS.get(z, ""):
                self.rights = self.rights.replace(r, "")
        self.half = 0 if take or c in "Pp" else self.half + 1
        self.full += not w
        self.white = not w
        return saved

    def _unmake(self, saved):
        self.b, self.rights, self.ep, self.half, self.full, self.white = saved

    def _legal(self):
        for m in self._pseudo():
            saved = self._make(*m)
            safe = not self.in_check(not self.white)
            self._unmake(saved)
            if safe:
                yield m

    def legal(self):
        return [] if self.over else [nm(s) + nm(t) + q for s, t, q in self._legal()]

    def play(self, move):
        if move not in self.legal():
            raise ValueError(f"illegal move: {move}")
        self._make(sq(move[:2]), sq(move[2:4]), move[4:])
        self.moves.append(move)
        self.log.append(f"{'Black' if self.white else 'White'} {move}")
        self._note()
        self._check_end()

    def _note(self):
        # The en passant square only makes a position different if the capture is really possible.
        ep = self.ep if self.ep is not None and any(t == self.ep and self.b[s] in "Pp" for s, t, _ in self._legal()) else None
        self.key = (tuple(self.b), self.white, self.rights, ep)
        self.seen[self.key] = self.seen.get(self.key, 0) + 1

    def _check_end(self):
        if next(self._legal(), None) is None:
            self.over = True
            if self.in_check(self.white):
                self.winner, self.reason = (1 if self.white else 0), "checkmate"
            else:
                self.reason = "stalemate"
        elif self.half >= 100:
            self.over, self.reason = True, "fifty moves"
        elif self.seen[self.key] >= 3:
            self.over, self.reason = True, "repetition"
        elif self._bare():
            self.over, self.reason = True, "not enough pieces"
        elif self.full > self.max_rounds:
            self.over, self.reason = True, "move limit"
        if self.over:
            self.log.append(self.reason)

    def _bare(self):
        rest = [(c.lower(), (s + s // 8) % 2) for s, c in enumerate(self.b) if c and c not in "Kk"]
        return (not rest or (len(rest) == 1 and rest[0][0] in "bn")
                or (all(k == "b" for k, _ in rest) and len({colour for _, colour in rest}) == 1))

    def fen(self):
        rows = []
        for y in range(7, -1, -1):
            row, n = "", 0
            for c in self.b[y * 8:y * 8 + 8]:
                if c:
                    row += (str(n) if n else "") + c
                    n = 0
                else:
                    n += 1
            rows.append(row + (str(n) if n else ""))
        return " ".join(["/".join(rows), "w" if self.white else "b", self.rights or "-",
                         "-" if self.ep is None else nm(self.ep), str(self.half), str(self.full)])

    def view(self):
        return {"game": self.name, "you": self.turn, "colour": "white" if self.white else "black", "fen": self.fen(),
                "check": self.in_check(self.white), "history": self.moves[-40:]}
