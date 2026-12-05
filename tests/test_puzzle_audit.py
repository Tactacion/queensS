import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from puzzle_audit import audit_board, parse_board

EXAMPLE = '''CCCCCCOOO
TVVVWCCCO
TTTVWCGGO
BVVVWYGYO
BVPPPYGYO
BVVVPYYYO
BBBBPOOYO
BBBBBOOYO
BBBOOOOOO'''


def oracle(rows):
    """Independent exhaustive permutation oracle for small boards."""
    return [p for p in itertools.permutations(range(len(rows)))
            if all(abs(a-b) > 1 for a, b in zip(p, p[1:]))
            and len({rows[r][c] for r, c in enumerate(p)}) == len(rows)]


class PuzzleAuditTests(unittest.TestCase):
    def test_single_cell(self):
        result = audit_board(('A',))
        self.assertEqual(result['status'], 'unique')
        self.assertEqual(result['witnesses'], [[0]])
        self.assertTrue(result['search_complete'])

    def test_impossible(self):
        result = audit_board(('AA', 'BB'))
        self.assertEqual(result['status'], 'unsatisfiable')
        self.assertEqual(result['witnesses'], [])
        self.assertTrue(result['search_complete'])

    def test_multiple(self):
        result = audit_board(('AAAA', 'BBBB', 'CCCC', 'DDDD'))
        self.assertEqual(result['status'], 'multiple')
        self.assertEqual(len(result['witnesses']), 2)
        self.assertEqual({tuple(w) for w in result['witnesses']}, set(oracle(('AAAA', 'BBBB', 'CCCC', 'DDDD'))))

    def test_distant_diagonals_allowed(self):
        rows = ('AAAAAA', 'BBBBBB', 'CCCCCC', 'DDDDDD', 'EEEEEE', 'FFFFFF')
        result = audit_board(rows)
        self.assertEqual(result['status'], 'multiple')
        # This fixture's first witness contains a non-adjacent diagonal.
        p = result['witnesses'][0]
        self.assertTrue(any(abs(p[i]-p[j]) == j-i for i in range(6) for j in range(i+2, 6)))

    def test_example_from_original_solver(self):
        rows = parse_board(EXAMPLE)
        result = audit_board(rows)
        self.assertEqual(result['status'], 'unique')
        self.assertEqual([tuple(w) for w in result['witnesses']], oracle(rows))
        for w in result['witnesses']:
            self.assertEqual(len(set(w)), 9)
            self.assertEqual(len({rows[r][c] for r,c in enumerate(w)}), 9)
            self.assertTrue(all(abs(a-b) > 1 for a,b in zip(w,w[1:])))

    def test_budget_unknown_never_claims_unique(self):
        rows = ('AAAA', 'BBBB', 'CCCC', 'DDDD')
        result = audit_board(rows, node_budget=1)
        self.assertEqual(result['status'], 'unknown')
        self.assertFalse(result['search_complete'])
        self.assertEqual(result['nodes_visited'], 1)
        for budget in range(2, 40):
            result = audit_board(rows, node_budget=budget)
            self.assertNotEqual(result['status'], 'unique')
            self.assertLessEqual(result['nodes_visited'], budget)

    def test_malformed_inputs(self):
        for board in ('', 'AA\nB', 'AA\nAA', 'AB\nC ', 'A A\nBBB\nCCC', 'A'*21):
            with self.subTest(board=board), self.assertRaises(ValueError):
                parse_board(board)
        for budget in (0, -1, True, 2.5):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                audit_board(('A',), node_budget=budget)

    def test_randomized_oracle_agreement(self):
        rng = random.Random(872)
        for n in range(3, 8):
            labels = 'ABCDEFG'[:n]
            for _ in range(40):
                cells = list(labels) + rng.choices(labels, k=n*n-n)
                rng.shuffle(cells)
                rows = tuple(''.join(cells[i:i+n]) for i in range(0,n*n,n))
                expected = oracle(rows)
                result = audit_board(rows)
                self.assertEqual(result['status'], ('multiple' if len(expected)>1 else 'unique' if expected else 'unsatisfiable'), rows)
                self.assertTrue(all(tuple(w) in expected for w in result['witnesses']))
                self.assertEqual(len(result['witnesses']), min(2,len(expected)))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp)/'board.txt'
            board.write_text('A\n')
            cmd = [sys.executable, str(Path(__file__).resolve().parents[1]/'puzzle_audit.py'), str(board)]
            good = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0)
            self.assertEqual(json.loads(good.stdout)['status'], 'unique')
            unknown = subprocess.run(cmd+['--node-budget','1'], capture_output=True, text=True)
            self.assertEqual(unknown.returncode, 2)
            self.assertEqual(json.loads(unknown.stdout)['status'], 'unknown')


if __name__ == '__main__':
    unittest.main()
