# queensS

Solver for the Queens game: a square board split into colour regions that needs exactly one queen in every row, column and region, with no two queens touching (diagonals included). `solver.py` makes one Z3 Bool per cell, adds those four rules as constraints, asks Z3 for a model and opens the solved board as an HTML table in the default browser.

![Overview: solver.py parses the board string into colour regions, hands the rules to Z3 as constraints, renders the model as an HTML table and writes it to a temp file that opens in the browser](docs/figures/overview.svg)

*Figure 1 - the path from the board string to the browser. The four blue boxes are the functions in `solver.py`, Z3 is the only outside library, and the temp HTML file is the only file the script writes.*

## Run

```
pip install z3-solver
python solver.py
```

Opens the solved board in the default browser and prints the time Z3 took (`Solution found in {solve_time:.4f} seconds`). If Z3 finds no placement it prints `No solution found!` and opens nothing.

There is no requirements file or run script in the repo and no version is pinned. `z3-solver` is the usual package name for the `z3` import, and the run command is just the script run directly. Neither command was re-run for this write-up.

To solve another board, edit `board` and `color_to_name_mapping` near the bottom of `solver.py`. One letter per cell, one line per row, and every letter mapped to a CSS colour name.

## How It Works

Everything is in `solver.py` and runs top to bottom when the file is executed.

- `convert_to_colored_regions` - splits the board string into rows and groups the cells by colour name, `{colour: [(r, c), ...]}` (the board size is the number of rows)
- `solve_queens_game` - makes a `Bool` named `cell_r_c` for every cell, adds the rules below, calls `solver.check()` and reads every cell's value out of the model (returns `None, None` if the answer is not `sat`)
- `html_print_board` - builds an HTML table, one `<td>` per cell with the region colour as background and a chess queen character in the cells that are true
- `open_html_in_browser` - writes the HTML to a temp `.html` file and opens it with `webbrowser.open` as a `file://` URL

The four rules as they go into Z3:

- one queen per row - `Sum` of `If(cell, 1, 0)` over the row `== 1`
- one queen per column - the same sum over the column
- one queen per colour region - the same sum over the region's cells
- no two queens touching - `Implies(cell, Not(neighbour))` for every cell and each of its up to 8 neighbours

For the 9x9 board in the file that is 81 Bools and 571 `solver.add` calls: 27 sums (9 rows, 9 columns, 9 regions) and 544 implications.

## Example

The board in `solver.py` is 9x9 with 9 regions:

```python
board = """
CCCCCCOOO
TVVVWCCCO
TTTVWCGGO
BVVVWYGYO
BVPPPYGYO
BVVVPYYYO
BBBBPOOYO
BBBBBOOYO
BBBOOOOOO
"""
```

`color_to_name_mapping` gives every letter a colour name (`C` cyan, `O` orange, `T` red, `V` purple, `W` gray, `G` green, `B` blue, `Y` yellow, `P` pink). The name is both the region id and the cell background in the HTML table.

An exhaustive search over the same four rules (done separately for this write-up) finds exactly one valid placement for this board, so that is the one the script should show. Row by row from the top, the queens sit in columns 5, 0, 4, 6, 3, 1, 7, 2, 8 (counting from 0).

![Example: the 9x9 board hardcoded in solver.py and the only queen placement that satisfies the four rules](docs/figures/example.svg)

*Figure 2 - the hardcoded board and its only valid placement. Illustrative - worked out by exhaustive search for this write-up, not by running `solver.py`.*

## Optimizations Implemented (marked in code with opt: comments)

- `solver.py` `html_print_board()` - builds one `(r, c) -> colour` dict before the table loop - it was scanning the region lists for every cell, O(n^2) per cell and O(n^4) for the table, now O(1) and O(n^2) (on the 9x9 board: 3321 tuple comparisons before, an 81-entry dict and 81 lookups now)

The HTML that comes out is the same. At this size nobody will notice the difference.

## Optimizations Worth Doing Next (not done here)

- `solver.py` `solve_queens_game()`, the no-touching loop - every neighbour pair is added twice (once from each cell), and the 4 orthogonal neighbours are already ruled out by the row and column sums. On 9x9 that is 544 implications where the 128 diagonal pairs, added once each, say the same thing. Not done because it changes what Z3 is given, so on a board with more than one solution it could return a different valid placement, and that cannot be checked without running it.
- `solver.py` `solve_queens_game()`, the exactly-one rules - built as integer sums over `If(cell, 1, 0)`. Z3 has `PbEq` for this (`PbEq([(cell, 1), ...], 1)`), which says the same thing without integer arithmetic. Not measured, and the same catch applies.
- `solver.py` `solve_queens_game()`, reading the model - `model.evaluate` is called without `model_completion=True`, so a cell that Z3 leaves out of the model would come back as an expression instead of a value. Passing the flag removes the doubt. Not clear from the code whether that can happen with this encoding, so it is listed and not changed.

## Issues & Special Notes

- the board and the colour map are hardcoded (the block under `# Your board and color mapping`) - no command line arguments, no input file
- no `if __name__ == "__main__":` guard - importing `solver` solves the board and opens the browser
- every run that finds a solution leaves a temp `.html` file behind - it is created with `delete=False` and nothing removes it
- regions are keyed by colour name, not by letter - two letters mapped to the same colour become one region, and a region does not have to be connected
- the board is not validated - a letter missing from the mapping raises `KeyError`, and the size is the row count alone, so a row longer than that raises `IndexError` when the region rule is built (a shorter row leaves cells with no region, drawn white)
- only one model is read - if a board has several solutions the script shows whichever one Z3 returns and does not say there are more
- the printed time covers `solver.check()` only - building the constraints and opening the browser are not in it
- no requirements file - in the code the only sign of the dependency is the `z3` import on line 1, and no version is pinned

## Requirements

- Python 3.6+ (f-strings)
- Z3's Python bindings, `pip install z3-solver` (imported as `z3`) - the only import outside the standard library (no requirements file and no pinned version in the repo, so that is the usual package name for this import)
- a browser that `webbrowser.open` can launch - the solved board is not shown anywhere else

One script, one hardcoded board, no tests. Right now solving anything else means editing the file.
