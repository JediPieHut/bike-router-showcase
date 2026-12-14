"""Checks for the saved scenarios and the public parts of the benchmark.

Run from this folder:  python -m unittest -v
The OR-Tools test is skipped if OR-Tools is not installed.
"""
import csv
import unittest

import run_benchmark as b


class ScenarioFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.load_scenarios()

    def test_counts_and_seeds(self):
        cases = self.data['cases']
        self.assertEqual(len(cases), len(b.SIZES) * b.PER_SIZE)
        self.assertEqual(sorted(c['stops'] for c in cases), sorted(list(b.SIZES) * b.PER_SIZE))
        seeds = [c['seed'] for c in cases]
        self.assertEqual(seeds, list(range(b.FIRST_SEED, b.FIRST_SEED + len(cases))))

    def test_points_are_fictional_and_inside_the_box(self):
        box = b.BOX
        for c in self.data['cases']:
            pts = c['points']
            self.assertEqual(len(pts), c['stops'] + 1)
            for lat, lon in pts:
                # Snapping can move a point up to 25 m, so allow a small margin.
                self.assertTrue(box['south'] - 0.0005 <= lat <= box['north'] + 0.0005)
                self.assertTrue(box['west'] - 0.0005 <= lon <= box['east'] + 0.0005)
            for i, p in enumerate(pts):
                for q in pts[i + 1:]:
                    self.assertGreaterEqual(b.metres(p, q), b.MIN_GAP_M)

    def test_matrices_are_complete(self):
        for c in self.data['cases']:
            n = c['stops'] + 1
            for key in ('durations', 'distances'):
                m = c[key]
                self.assertEqual(len(m), n)
                self.assertTrue(all(len(r) == n and all(v is not None and v >= 0 for v in r) for r in m))


class Methods(unittest.TestCase):
    def test_nearest_first_visits_every_stop(self):
        case = b.load_scenarios()['cases'][0]
        order, _ = b.nearest_first(case)
        b.check(order, case['stops'])

    def test_nearest_by_road_follows_driving_time(self):
        case = dict(stops=3, durations=[[0, 4, 40, 20], [66, 0, 5, 42], [12, 19, 0, 7], [880, 75, 47, 0]],
                    distances=[[0, 1, 1, 1]] * 4)
        self.assertEqual(b.nearest_road(case)[0], [1, 2, 3])

    def test_exact_solver_matches_brute_force(self):
        import itertools
        import random
        rng = random.Random(1)
        d = [[0 if i == j else rng.randint(1, 99) for j in range(7)] for i in range(7)]
        brute = min(sum(d[a][c] for a, c in zip((0, *p), p)) for p in itertools.permutations(range(1, 7)))
        self.assertEqual(b.shortest_open_route(d), brute)

    def test_bad_routes_are_rejected(self):
        for bad in ([1], [1, 1], [0, 2], [1, 2, 3]):
            with self.assertRaises(ValueError):
                b.check(bad, 2)

    def test_open_route_is_scored_on_directed_matrix(self):
        case = dict(stops=3, durations=[[0, 4, 40, 20], [66, 0, 5, 42], [12, 19, 0, 7], [880, 75, 47, 0]],
                    distances=[[0, 1, 1, 1]] * 4)
        self.assertEqual(b.road_cost(case, [1, 2, 3]), (16, 3))
        self.assertEqual(b.road_cost(case, [3, 2, 1]), (20 + 47 + 19, 3))

    def test_ortools_finds_the_cheap_open_route(self):
        try:
            import ortools  # noqa: F401
        except ImportError:
            self.skipTest('OR-Tools not installed')
        case = dict(stops=3, durations=[[0, 4, 40, 20], [66, 0, 5, 42], [12, 19, 0, 7], [880, 75, 47, 0]])
        order, extra = b.ortools(case, 1)
        self.assertEqual(order, [1, 2, 3])
        self.assertTrue(extra['status'].startswith('ROUTING_'))


class PublishedResults(unittest.TestCase):
    def test_every_published_route_matches_its_matrix(self):
        path = b.RESULTS / 'runs.csv'
        if not path.exists():
            self.skipTest('no results yet')
        cases = {c['id']: c for c in b.load_scenarios()['cases']}
        with path.open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({r['scenario'] for r in rows}, set(cases))
        for r in rows:
            case = cases[r['scenario']]
            order = [int(x) for x in r['order'].split()]
            b.check(order, case['stops'])
            secs, _ = b.road_cost(case, order)
            self.assertAlmostEqual(secs, float(r['drive_seconds']), places=1)


if __name__ == '__main__':
    unittest.main()
