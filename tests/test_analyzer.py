import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class ValidationTests(unittest.TestCase):
    def test_seeded_dataset(self):
        payload = {'algorithms': ['merge'], 'size': 100, 'seed': 7}
        self.assertEqual(app.prepare(payload), app.prepare(payload))

    def test_limits(self):
        for payload in ({'algorithms': []}, {'algorithms': ['bubble'], 'size': 3001},
                        {'algorithms': ['merge'], 'values': [True]},
                        {'algorithms': ['quick'], 'runs': 2}):
            with self.assertRaises(ValueError):
                app.prepare(payload)

    def test_patterns(self):
        for pattern in ('random', 'sorted', 'reversed', 'nearly', 'duplicates'):
            _, _, _, values = app.prepare({'algorithms': ['quick'], 'size': 20, 'pattern': pattern})
            self.assertEqual(len(values), 20)
            if pattern == 'sorted':
                self.assertEqual(values, sorted(values))
            if pattern == 'reversed':
                self.assertEqual(values, sorted(values, reverse=True))


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.build_engine()

    def test_all_sorts(self):
        values = [5, -3, 5, 0, 2, -3, 1]
        results = app.analyze({'algorithms': list(app.ALGORITHMS[:5]), 'values': values, 'runs': 3})
        for result in results['results']:
            self.assertEqual(result['preview'], sorted(values))
            self.assertGreaterEqual(result['elapsed_ns'], 0)
            self.assertEqual(len(result['samples_ns']), 3)

    def test_search_indices(self):
        result = app.analyze({'algorithms': ['linear', 'binary'], 'values': [9, 2, 5], 'key': 9})
        self.assertEqual([r['found_index'] for r in result['results']], [0, 2])
        missing = app.analyze({'algorithms': ['linear', 'binary'], 'values': [9, 2, 5], 'key': 3})
        self.assertEqual([r['found_index'] for r in missing['results']], [-1, -1])

    def test_invalid_engine_input(self):
        process = subprocess.run([str(app.ENGINE), 'unknown'], input='1 0 1\n0\n', text=True, capture_output=True)
        self.assertNotEqual(process.returncode, 0)


if __name__ == '__main__':
    unittest.main()
