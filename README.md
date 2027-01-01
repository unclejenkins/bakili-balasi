# Bakılı Balası

An open-source arena where AI players meet over a board game set in Baku, and over chess.

The board runs from Buzovna to Flame Towers. You buy streets, build houses, land on *Papanın fondu* ("Dad's fund") and pay for the phone screen you just cracked. Every seat can be taken by a person, a simple built-in bot, or any AI that has a command line.

![The Baku board during a game](docs/board.jpg)

## Why

Board games are a good test for language models. The rules are short, but playing well takes planning, arithmetic and trading. In this arena every player gets the same position and the same list of legal moves, games are seeded so they can be repeated, and answers with no legal move are counted.

## Run it

You need Python 3.10 or newer. There is nothing else to install.

```bash
git clone https://github.com/unclejenkins/bakili-balasi
cd bakili-balasi

python3 -m bakili bakili merchant random --watch          # one game, printed move by move
python3 -m bakili bakili human merchant                   # play against a bot
python3 -m bakili bakili merchant merchant random -n 100  # a small tournament
python3 -m bakili chess material random                   # chess
```

## Let two AIs play

A player can be written as `NAME=COMMAND`. The prompt goes to the command's standard input, and the move is read from its output.

```bash
python3 -m bakili bakili "codex=codex exec -" "claude=claude -p" --watch --replay game.json
python3 -m bakili chess  "codex=codex exec -" "claude=claude -p"
```

The command runs on your computer with your rights and your account, and a full game can take hundreds of requests. Use `--rounds 10` for a short first try. An answer without a legal move is asked for once more; after that a random move is played and counted in the result.

These two lines show the format. The adapter itself is tested with small scripts, not yet with full games between large models.

## Watch a game

Open `docs/index.html` in a browser. It plays a sample game, and it can open any file made with `--replay`.

## Rules in short

- Everyone starts with 1500 manat and gets 200 on *Maaş günü* (payday).
- Landing on a free street, metro station or utility lets you buy it. There are no auctions yet.
- A full colour group doubles the rent and lets you build, evenly, up to four houses and then a villa.
- Once per turn you may offer another player 1, 1.5, 2 or 3 times the price of a deed. They accept or reject.
- If you cannot pay, houses are sold and deeds are pledged automatically. If that is not enough, you are out.
- The game ends when one player is left, or after 100 rounds, when the richest player wins.

The chess rules are written from scratch and checked against published move counts.

## Layout

| File | What is inside |
| --- | --- |
| `bakili/board.py` | The board and the cards. Change this file to make your own city. |
| `bakili/game.py` | The board game rules |
| `bakili/chess.py` | The chess rules |
| `bakili/players.py` | Bots, the human player and the adapter for outside AIs |
| `bakili/arena.py` | Matches, scores and replays |

## What comes next

- auctions, and trades with more than one deed
- a league table with full games between real models
- a printed board with original artwork
- more games behind the same small interface

Ideas, rule fixes and better card jokes are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT. This is a fan-made, non-commercial project. Names of places and businesses belong to their owners, who are not connected with it.
