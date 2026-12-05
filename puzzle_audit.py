"""Dependency-free uniqueness audit for region-constrained Queens puzzles.

Queens occupy distinct rows, columns, and regions, and may not touch
(including diagonally). Unlike chess, distant diagonals are allowed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

MAX_SIZE = 20


def parse_board(text: str) -> tuple[str, ...]:
    """Read a square grid of single-character region identifiers."""
    rows = tuple(text.strip("\r\n").splitlines())
    n = len(rows)
    if not 1 <= n <= MAX_SIZE:
        raise ValueError(f"board size must be in [1, {MAX_SIZE}]")
    if any(len(row) != n or any(c.isspace() for c in row) for row in rows):
        raise ValueError("board must be square with no whitespace inside rows")
    if len(set(''.join(rows))) != n:
        raise ValueError("an n×n board must contain exactly n distinct regions")
    return rows


def audit_board(rows: Sequence[str], *, node_budget: int = 1_000_000) -> dict:
    """Find up to two witnesses; report unknown if the search budget expires.

    A witness is a list of zero-based queen columns in row order. A unique
    result requires exhausting all remaining possibilities, not merely
    finding a first solution. 'multiple' proves at least two, not exactly two.
    """
    if type(node_budget) is not int or node_budget < 1:
        raise ValueError("node_budget must be a positive integer")
    rows = parse_board('\n'.join(rows))
    n = len(rows)
    region_ids = {name: i for i, name in enumerate(sorted(set(''.join(rows))))}
    regions = [[1 << region_ids[c] for c in row] for row in rows]
    full = (1 << n) - 1
    witnesses: list[list[int]] = []
    visited = 0
    exhausted = False
    chosen: list[int] = []

    def search(row: int, used_cols: int, used_regions: int, previous: int) -> None:
        nonlocal visited, exhausted
        if len(witnesses) == 2 or exhausted:
            return
        if visited >= node_budget:
            exhausted = True
            return
        visited += 1
        if row == n:
            witnesses.append(chosen.copy())
            return
        # Distinct columns already exclude vertical touching. Only the
        # previous row can contain diagonally adjacent queens.
        adjacent = ((1 << previous) << 1 | (1 << previous) >> 1) if row else 0
        available = full & ~(used_cols | adjacent)
        while available and not exhausted and len(witnesses) < 2:
            bit = available & -available
            available ^= bit
            column = bit.bit_length() - 1
            region = regions[row][column]
            if region & used_regions:
                continue
            chosen.append(column)
            search(row + 1, used_cols | bit, used_regions | region, column)
            chosen.pop()

    search(0, 0, 0, 0)
    status = ('multiple' if len(witnesses) == 2 else 'unknown' if exhausted
              else 'unique' if witnesses else 'unsatisfiable')
    return {
        'status': status,
        'size': n,
        'witnesses': witnesses,
        'nodes_visited': visited,
        'node_budget': node_budget,
        'search_complete': not exhausted and len(witnesses) < 2,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path, help='text file with one grid row per line')
    parser.add_argument('--node-budget', type=int, default=1_000_000)
    args = parser.parse_args()
    try:
        result = audit_board(parse_board(args.board.read_text(encoding='utf-8')),
                             node_budget=args.node_budget)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 2 if result['status'] == 'unknown' else 0


if __name__ == '__main__':
    raise SystemExit(main())
