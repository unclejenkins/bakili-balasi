# Contributing

1. Fork the repository and make a branch.
2. Change what you need. The project uses only the Python standard library, and it should stay that way.
3. Run the tests: `python3 -m unittest discover -s tests`
4. If you changed the board, rebuild the sample page: `PYTHONPATH=. python3 docs/build.py`
5. Open a pull request and say what changed and why.

**A new bot** is a class with a `name` and a `choose(game, moves)` method that returns one of `moves`. Add it to `BUILT_IN` in `bakili/players.py`.

**A new game** is a class with `turn`, `over`, `winner`, `round`, `log`, `legal()`, `play(move)` and `view()`. Add it to `GAMES` in `bakili/arena.py` and describe the rules in `RULES`.

Card texts are in Azerbaijani. Jokes should be kind: nobody's religion, looks or family.
