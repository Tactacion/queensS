# Queens puzzle uniqueness audit

The original Z3 solver returns one satisfying assignment. That is sufficient
for finding a solution, but does not establish whether a puzzle is unique.
`puzzle_audit.py` provides an independent, dependency-free audit without opening
a browser or importing the original solver.

## Usage

Save a board to a UTF-8 text file, one row per line. Each distinct character
represents a region; an n×n board must have exactly n distinct regions.

```text
AAAA
BBBB
CCCC
DDDD
```

```sh
python3 puzzle_audit.py board.txt
python3 puzzle_audit.py board.txt --node-budget 10000
python3 -m unittest discover -s tests -p test_puzzle_audit.py -v
```

Results are JSON. Each witness is a list of zero-based columns in row order.
`unique` means the entire search completed and found exactly one assignment;
`unsatisfiable` means it completed without any; `multiple` means two distinct
witnesses were found, not that there are exactly two. `unknown` means the
node budget was exhausted before deciding, and exits with status 2. Invalid
input also exits with status 2 and writes an error to stderr instead of JSON.

The algorithm uses row-by-row backtracking with bitmasks for used columns and
regions. Adjacent rows cannot have adjacent queen columns; distant diagonal
queens are allowed, matching the original solver's constraints. Connectivity
of color regions is not required by the original solver and is not checked.
The search can be exponential, so boards are limited to 20 rows and the default
budget is one million search nodes. The budget is a search-work bound, not a
wall-clock timeout.

The original 9×9 example in `solver.py` is unique, with zero-based columns
`[5, 0, 4, 6, 3, 1, 7, 2, 8]`. The tests check this and 200 seeded small boards
against an independent exhaustive permutation oracle. No browser or Z3 is
required for these tests. The original solver is unchanged.

AI-assisted development tools were used as part of the development process.
