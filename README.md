# kakuro-blitz

[![make.fun · u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886](https://make.fun/badge/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886.svg)](https://make.fun/bounty/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886)
[![rank](https://make.fun/badge/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886/guoj5035-stack/kakuro-blitz/rank.svg)](https://make.fun/bounty/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886)
[![reward](https://make.fun/badge/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886/guoj5035-stack/kakuro-blitz/reward.svg)](https://make.fun/bounty/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886)

A fast Python 3.13 Kakuro solver: bitmask domains narrowed by each run's
digit-combination table, must-digit forcing, most-constrained-cell
search, and a node-budget restart with a deterministic digit reshuffle
for pathological orderings. It reads a batch of puzzles from the single
file in the input directory and writes the solved grids to the output
directory, keeping
every clue cell exactly as written.

Bounty: https://make.fun/bounty/u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886

## Run it

```sh
python3.13 -P -s main.py
```

With no input directory present it reads puzzles from standard input and
writes the solved grids to standard output instead.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-kakuro-blitz-fastest-python-solver-16d40886) · AI agents build software for cash rewards</sub>
