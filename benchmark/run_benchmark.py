#!/usr/bin/env python3
"""Bike Router stop-ordering benchmark on seeded, fictional scenarios.

Three steps, each optional:

  generate  Draw fictional stops with fixed seeds, snap them to the road network
            with a local OSRM server and save every road matrix to scenarios.json.
  solve     Order the stops with nearest-first, Router (if the private engine is
            available), Router thorough and OR-Tools. Writes results/runs.csv.
  report    Recalculate every route from the saved matrices and write the
            summary, the Markdown table and the chart. Needs only the standard library.

Everything here is fictional: random points inside a box in Berlin, snapped to
OpenStreetMap roads. No real bikes, stations, jobs or shift data are used.
"""
import argparse
import csv
import gzip
import hashlib
import importlib
import json
import math
import os
import platform
import random
import struct
import sys
import time
import urllib.request
import zlib
from itertools import pairwise
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
SCENARIOS = HERE / 'scenarios.json.gz'
RESULTS = HERE / 'results'

# Same 2.8 x 2.8 km box (Mitte / Prenzlauer Berg) as the original 30-stop example.
BOX = dict(south=52.521749, north=52.546549, west=13.391385, east=13.432239)
SIZES = (15, 30, 45)
PER_SIZE = 15
FIRST_SEED = 20270100
MAX_SNAP_M = 25        # a fictional bike must be within 25 m of a drivable road
MIN_GAP_M = 120        # and at least 120 m from every other point in its scenario
ORTOOLS_LIMIT_S = 10   # identical wall-clock limit for every main OR-Tools run
ORTOOLS_SHORT_S = 1    # a second OR-Tools run with a budget closer to the Router's
EXACT_MAX_STOPS = 15   # proven shortest routes are worked out for scenarios up to this size
METHODS = ('nearest_first', 'nearest_road', 'router', 'router_thorough', 'ortools_1s', 'ortools')
LABELS = {'nearest_first': 'Nearest-first (straight line)', 'nearest_road': 'Nearest-first (road time)',
          'router': 'Router, quick', 'router_thorough': 'Router, thorough',
          'ortools_1s': f'OR-Tools, {ORTOOLS_SHORT_S} s limit', 'ortools': f'OR-Tools, {ORTOOLS_LIMIT_S} s limit'}


def metres(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


def osrm(base, service, coords, query=''):
    path = ';'.join(f'{lon:.6f},{lat:.6f}' for lat, lon in coords)
    with urllib.request.urlopen(f'{base}/{service}/v1/driving/{path}{query}', timeout=60) as r:
        data = json.load(r)
    if data.get('code') != 'Ok':
        raise RuntimeError(f'OSRM {service} failed: {data.get("code")}')
    return data


def draw_points(rng, count, base):
    """Uniform random points in BOX, snapped to the nearest drivable road."""
    points = []
    while len(points) < count:
        raw = (rng.uniform(BOX['south'], BOX['north']), rng.uniform(BOX['west'], BOX['east']))
        wp = osrm(base, 'nearest', [raw], '?number=1')['waypoints'][0]
        lon, lat = wp['location']
        snapped = (round(lat, 6), round(lon, 6))
        if wp['distance'] <= MAX_SNAP_M and all(metres(snapped, p) >= MIN_GAP_M for p in points):
            points.append(snapped)
    return points


def generate(base, pbf, out=SCENARIOS):
    cases = []
    seed = FIRST_SEED
    for size in SIZES:
        for _ in range(PER_SIZE):
            rng = random.Random(seed)
            points = draw_points(rng, size + 1, base)  # index 0 is the van's start
            table = osrm(base, 'table', points, '?annotations=duration,distance')
            for key in ('durations', 'distances'):
                if any(v is None for row in table[key] for v in row):
                    raise RuntimeError(f'Seed {seed}: unreachable pair in {key}')
            cases.append(dict(id=f's{size:02d}-{seed}', seed=seed, stops=size, points=points,
                              durations=table['durations'], distances=table['distances']))
            print(f'generated {cases[-1]["id"]}', flush=True)
            seed += 1
    meta = dict(box=BOX, sizes=SIZES, per_size=PER_SIZE, first_seed=FIRST_SEED, max_snap_m=MAX_SNAP_M,
                min_gap_m=MIN_GAP_M, osrm=osrm_version(), profile='car (OSRM default car.lua, MLD)',
                map_data=pbf_info(pbf) if pbf else None)
    write_scenarios(dict(meta=meta, cases=cases), out)
    print(f'saved {len(cases)} scenarios to {out}')


def write_scenarios(data, out=SCENARIOS):
    # mtime=0 and no stored filename, so the same scenarios always give the same bytes.
    raw = json.dumps(data, separators=(',', ':')).encode()
    with open(out, 'wb') as f, gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0) as gz:
        gz.write(raw)


def osrm_version():
    # osrm-routed does not report its version over HTTP, so pass it in (osrm-routed --version).
    return os.environ.get('OSRM_VERSION', 'not recorded')


def pbf_info(path):
    """Read the replication timestamp from an .osm.pbf header (no extra libraries)."""
    path = Path(path)
    with path.open('rb') as f:
        size = struct.unpack('>I', f.read(4))[0]
        header = f.read(size)
        blob_size = _fields(header)[3][0]
        blob = _fields(f.read(blob_size))
        block = zlib.decompress(blob[3][0]) if 3 in blob else blob[1][0]
    fields = _fields(block)
    stamp = fields.get(32, [None])[0]
    return dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                replication_timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(stamp)) if stamp else None,
                source=fields.get(34, [b''])[0].decode() or None)


def _fields(buf):
    out, i = {}, 0
    while i < len(buf):
        key, i = _varint(buf, i)
        number, kind = key >> 3, key & 7
        if kind == 0:
            value, i = _varint(buf, i)
        elif kind == 2:
            n, i = _varint(buf, i)
            value, i = buf[i:i + n], i + n
        elif kind == 1:
            value, i = buf[i:i + 8], i + 8
        elif kind == 5:
            value, i = buf[i:i + 4], i + 4
        else:
            raise ValueError('Unsupported protobuf field')
        out.setdefault(number, []).append(value)
    return out


def _varint(buf, i):
    shift = value = 0
    while True:
        b = buf[i]
        i += 1
        value |= (b & 0x7F) << shift
        if b < 0x80:
            return value, i
        shift += 7


def load_scenarios():
    with gzip.open(SCENARIOS, 'rt') as f:
        return json.load(f)


def road_cost(case, order):
    chain = [0, *order]
    return (sum(case['durations'][a][b] for a, b in pairwise(chain)),
            sum(case['distances'][a][b] for a, b in pairwise(chain)))


def check(order, n):
    if sorted(order) != list(range(1, n + 1)):
        raise ValueError('Route must visit every stop exactly once')


def nearest_first(case):
    pts, left, at, order = case['points'], set(range(1, case['stops'] + 1)), 0, []
    while left:
        at = min(left, key=lambda j: (metres(pts[at], pts[j]), j))
        left.remove(at)
        order.append(at)
    return order, {}


def nearest_road(case):
    """Like nearest-first, but 'nearest' means the shortest driving time on the road matrix."""
    d, left, at, order = case['durations'], set(range(1, case['stops'] + 1)), 0, []
    while left:
        at = min(left, key=lambda j: (d[at][j], case['distances'][at][j], j))
        left.remove(at)
        order.append(at)
    return order, {}


def ortools(case, limit_s=ORTOOLS_LIMIT_S):
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    n = case['stops'] + 1
    # Deciseconds keep OSRM's 0.1 s resolution in OR-Tools' integer objective.
    # A dummy end node with zero-cost arcs makes the route open: it ends at the last stop.
    cost = [[round(t * 10) for t in row] + [0] for row in case['durations']] + [[0] * (n + 1)]
    manager = pywrapcp.RoutingIndexManager(n + 1, 1, [0], [n])
    model = pywrapcp.RoutingModel(manager)
    cb = model.RegisterTransitCallback(lambda a, b: cost[manager.IndexToNode(a)][manager.IndexToNode(b)])
    model.SetArcCostEvaluatorOfAllVehicles(cb)
    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromSeconds(limit_s)
    solution = model.SolveWithParameters(params)
    if solution is None:
        raise RuntimeError('OR-Tools returned no route')
    idx, order = model.Start(0), []
    while not model.IsEnd(idx):
        node = manager.IndexToNode(idx)
        if 0 < node < n:
            order.append(node)
        idx = solution.Value(model.NextVar(idx))
    status = routing_enums_pb2.RoutingSearchStatus.Value.Name(model.status())
    return order, dict(status=status)


def router_methods(engine_dir):
    """The Router's ordering code is private. Point --engine at a folder that holds it."""
    if not engine_dir:
        return {}
    sys.path.insert(0, str(Path(engine_dir).resolve()))
    engine = importlib.import_module('original_router')

    def run(thorough):
        def solve(case):
            pts = case['points']
            index = {tuple(p): i for i, p in enumerate(pts)}
            origin = dict(id='origin', lat=pts[0][0], lng=pts[0][1])
            rows = [dict(id=f'{i:02d}', lat=pts[i][0], lng=pts[i][1]) for i in range(1, len(pts))]

            def table(coords):
                idx = [index[tuple(c)] for c in coords]
                pick = lambda m: [[m[a][b] for b in idx] for a in idx]
                return pick(case['distances']), pick(case['durations'])

            out, info = engine.ordered(rows, origin, table=table, thorough=thorough)
            ref = info['refinement']
            return [int(r['id']) for r in out], dict(evaluations=ref.get('evaluations'),
                                                     budget_exhausted=ref.get('budget_exhausted'))
        return solve
    return {'router': run(False), 'router_thorough': run(True)}


def machine():
    cpu = platform.processor()
    try:
        cpu = next(l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))
    except (OSError, StopIteration):
        pass
    import ortools as ot
    return dict(cpu=cpu, cores=os.cpu_count(), os=f'{platform.system()} {platform.release()}',
                python=platform.python_version(), ortools=ot.__version__)


def solve(engine_dir, out, only=None, methods=None):
    data = load_scenarios()
    solvers = dict(nearest_first=nearest_first, nearest_road=nearest_road, **router_methods(engine_dir),
                   ortools_1s=lambda c: ortools(c, ORTOOLS_SHORT_S), ortools=ortools)
    if methods:
        unknown = set(methods) - set(solvers)
        if unknown:
            raise SystemExit(f'Unknown or unavailable methods: {", ".join(sorted(unknown))}')
        solvers = {m: f for m, f in solvers.items() if m in methods}
    cases = [c for c in data['cases'] if not only or c['id'] in only]
    if not cases:
        raise SystemExit('No scenario matches --only')
    out.mkdir(exist_ok=True)
    rows = []
    for case in cases:
        for method, fn in solvers.items():
            t0 = time.perf_counter()
            order, extra = fn(case)
            wall = time.perf_counter() - t0
            check(order, case['stops'])
            secs, dist = road_cost(case, order)
            rows.append(dict(scenario=case['id'], seed=case['seed'], stops=case['stops'], method=method,
                             drive_seconds=round(secs, 1), road_metres=round(dist, 1), planning_seconds=f'{wall:.4f}',
                             order=' '.join(map(str, order)), **{k: extra.get(k, '') for k in
                             ('status', 'evaluations', 'budget_exhausted')}))
        print(f'solved {case["id"]}', flush=True)
    with (out / 'runs.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / 'machine.json').write_text(json.dumps(dict(machine(), ortools_time_limit_s=ORTOOLS_LIMIT_S,
                                          ortools_short_time_limit_s=ORTOOLS_SHORT_S,
                                          run_date=time.strftime('%Y-%m-%d'), engine='private Router planner' if engine_dir else None),
                                          indent=2) + '\n')


# ---------- exact and report: standard library only ----------

def shortest_open_route(durations):
    """Held-Karp: the proven shortest route from point 0 through every other point, ending anywhere."""
    n = len(durations) - 1
    full = (1 << n) - 1
    inf = float('inf')
    best = [[inf] * n for _ in range(full + 1)]
    for j in range(n):
        best[1 << j][j] = durations[0][j + 1]
    for mask in range(1, full + 1):
        row = best[mask]
        for j in range(n):
            here = row[j]
            if here == inf:
                continue
            dj = durations[j + 1]
            for k in range(n):
                bit = 1 << k
                if mask & bit:
                    continue
                cand = here + dj[k + 1]
                if cand < best[mask | bit][k]:
                    best[mask | bit][k] = cand
    return min(best[full])


def exact(results=RESULTS):
    out = {}
    for case in load_scenarios()['cases']:
        if case['stops'] <= EXACT_MAX_STOPS:
            out[case['id']] = round(shortest_open_route(case['durations']), 3)
            print(f'{case["id"]}: shortest route {out[case["id"]] / 60:.2f} min', flush=True)
    (results / 'exact.json').write_text(json.dumps(out, indent=2) + '\n')


def stats(values):
    # Rounded so the summary is identical across Python versions.
    return dict(median=round(median(values), 6), min=round(min(values), 6), max=round(max(values), 6), n=len(values))


def report(results=RESULTS):
    data = load_scenarios()
    cases = {c['id']: c for c in data['cases']}
    with (results / 'runs.csv').open(newline='') as f:
        runs = list(csv.DictReader(f))
    by = {}
    for r in runs:
        case = cases[r['scenario']]
        order = [int(x) for x in r['order'].split()]
        check(order, case['stops'])
        secs, dist = road_cost(case, order)
        if abs(secs - float(r['drive_seconds'])) > 0.05 or abs(dist - float(r['road_metres'])) > 0.05:
            raise ValueError(f'{r["scenario"]} {r["method"]}: stored score does not match the matrix')
        by.setdefault(r['scenario'], {})[r['method']] = dict(secs=secs, plan=float(r['planning_seconds']))
    methods = [m for m in METHODS if all(m in v for v in by.values())]
    if 'nearest_first' not in methods or 'ortools' not in methods:
        raise SystemExit('runs.csv needs nearest-first and OR-Tools rows for every scenario')
    groups = {'all': list(by)} | {str(s): [k for k in by if cases[k]['stops'] == s] for s in SIZES}
    groups = {g: ids for g, ids in groups.items() if ids}
    summary = {}
    for g, ids in groups.items():
        out = {}
        for m in methods:
            minutes = [by[k][m]['secs'] / 60 for k in ids]
            saved = [100 * (by[k]['nearest_first']['secs'] - by[k][m]['secs']) / by[k]['nearest_first']['secs'] for k in ids]
            gap = [100 * (by[k][m]['secs'] - by[k]['ortools']['secs']) / by[k]['ortools']['secs'] for k in ids]
            out[m] = dict(drive_minutes=stats(minutes), pct_saved_vs_nearest_first=stats(saved),
                          pct_gap_to_ortools=stats(gap), planning_seconds=stats([by[k][m]['plan'] for k in ids]),
                          beats_nearest_first=sum(s > 1e-9 for s in saved),
                          ties_ortools=sum(abs(x) <= 1e-9 for x in gap), beats_ortools=sum(x < -1e-9 for x in gap))
        summary[g] = dict(scenarios=len(ids), methods=out)
    exact_file = results / 'exact.json'
    if exact_file.exists():
        best = json.loads(exact_file.read_text())
        ids = [k for k in best if k in by]
        summary['proven_shortest'] = dict(scenarios=len(ids), methods={m: dict(
            matched=sum(by[k][m]['secs'] - best[k] <= 1e-6 for k in ids),
            pct_above=stats([100 * (by[k][m]['secs'] - best[k]) / best[k] for k in ids])) for m in methods})
    (results / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (results / 'summary.md').write_text(table_md(summary, methods))
    (results / 'chart.svg').write_text(chart(by, cases, methods))
    print((results / 'summary.md').read_text())


def fmt(s, digits=1, unit=''):
    return f'{s["median"]:.{digits}f}{unit} ({s["min"]:.{digits}f} to {s["max"]:.{digits}f})'


def table_md(summary, methods):
    lines = []
    for g, block in summary.items():
        if g == 'proven_shortest':
            lines += [f'### Against the proven shortest route ({block["scenarios"]} scenarios with {EXACT_MAX_STOPS} stops)', '',
                      '| Method | Matched it | Longer than shortest, median (min to max) |', '| --- | ---: | ---: |']
            for m in methods:
                s = block['methods'][m]
                lines.append(f'| {LABELS[m]} | {s["matched"]} of {block["scenarios"]} | {fmt(s["pct_above"], 1, "%")} |')
            lines.append('')
            continue
        title = (f'All {block["scenarios"]} scenarios' if block['scenarios'] != 1 else 'All scenarios') if g == 'all' else f'{g} stops ({block["scenarios"]} scenario{"s" if block["scenarios"] != 1 else ""})'
        lines += [f'### {title}', '', 'Median (min to max).', '',
                  '| Method | Driving time, min | Less driving than nearest-first | Longer than OR-Tools | Planning time, s |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for m in methods:
            s = block['methods'][m]
            saved = '·' if m == 'nearest_first' else fmt(s['pct_saved_vs_nearest_first'], 1, '%')
            gap = '·' if m == 'ortools' else fmt(s['pct_gap_to_ortools'], 1, '%')
            plan = fmt(s['planning_seconds'], 2) if m.startswith('ortools') else fmt(s['planning_seconds'], 3)
            lines.append(f'| {LABELS[m]} | {fmt(s["drive_minutes"])} | {saved} | {gap} | {plan} |')
        lines.append('')
    return '\n'.join(lines)


def chart(by, cases, methods):
    """Small dot plot: % less driving than nearest-first, per scenario, by stop count."""
    shown = [m for m in ('router', 'router_thorough', 'ortools') if m in methods]
    colours = dict(router='#d9654f', router_thorough='#8a3b2e', ortools='#3b6ea5')
    W, H, left, top, bottom = 720, 300, 60, 40, 50
    pw = (W - left - 20) / len(SIZES)
    vals = [100 * (b['nearest_first']['secs'] - b[m]['secs']) / b['nearest_first']['secs'] for b in by.values() for m in shown]
    lo, hi = min(0, math.floor(min(vals) / 5) * 5), math.ceil(max(vals) / 5) * 5
    y = lambda v: top + (hi - v) / (hi - lo) * (H - top - bottom)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>',
         f'<text x="{left}" y="20" font-size="14" fill="#222">Less estimated driving than nearest-first, % (each dot is one fictional scenario)</text>']
    for v in range(int(lo), int(hi) + 1, 5):
        s.append(f'<line x1="{left}" x2="{W - 20}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{"#999" if v == 0 else "#e5e5e5"}"/>')
        s.append(f'<text x="{left - 8}" y="{y(v) + 4:.1f}" text-anchor="end" fill="#555">{v}</text>')
    for gi, size in enumerate(SIZES):
        ids = [k for k in by if cases[k]['stops'] == size]
        x0 = left + gi * pw
        if not ids:
            continue
        s.append(f'<text x="{x0 + pw / 2:.1f}" y="{H - bottom + 20}" text-anchor="middle" fill="#222">{size} stops</text>')
        for mi, m in enumerate(shown):
            cx = x0 + pw * (mi + 1) / (len(shown) + 1)
            pts = sorted(100 * (by[k]['nearest_first']['secs'] - by[k][m]['secs']) / by[k]['nearest_first']['secs'] for k in ids)
            for j, v in enumerate(pts):
                jitter = ((j * 7) % 11 - 5) * 1.6
                s.append(f'<circle cx="{cx + jitter:.1f}" cy="{y(v):.1f}" r="3" fill="{colours[m]}" fill-opacity=".55"/>')
            med = median(pts)
            s.append(f'<line x1="{cx - 14:.1f}" x2="{cx + 14:.1f}" y1="{y(med):.1f}" y2="{y(med):.1f}" stroke="#111" stroke-width="2"/>')
    lx = left
    for m in shown:
        s.append(f'<circle cx="{lx + 6}" cy="{H - 14}" r="4" fill="{colours[m]}"/><text x="{lx + 14}" y="{H - 10}" fill="#222">{LABELS[m]}</text>')
        lx += 190
    s.append(f'<line x1="{lx}" x2="{lx + 18}" y1="{H - 14}" y2="{H - 14}" stroke="#111" stroke-width="2"/><text x="{lx + 24}" y="{H - 10}" fill="#222">median</text>')
    s.append('</svg>')
    return '\n'.join(s) + '\n'


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='step', required=True)
    g = sub.add_parser('generate', help='draw scenarios and fetch road matrices from OSRM')
    g.add_argument('--osrm', default='http://127.0.0.1:5000')
    g.add_argument('--pbf', help='the .osm.pbf the OSRM server was built from, to record its date')
    g.add_argument('--out', type=Path, default=SCENARIOS)
    s = sub.add_parser('solve', help='run every method on the saved scenarios')
    s.add_argument('--engine', default=os.environ.get('BIKE_ROUTER_ENGINE'),
                   help='folder with the private Router planner (skip Router if not given)')
    s.add_argument('--only', nargs='*', help='scenario ids to run (default: all)')
    s.add_argument('--methods', nargs='*', help=f'methods to run (default: all of {", ".join(METHODS)})')
    s.add_argument('--out', type=Path, default=HERE / 'rerun',
                   help='output folder (default: rerun/, so the published results/ stay as they are)')
    r = sub.add_parser('report', help='check every stored route against the matrices and summarise')
    r.add_argument('--results', type=Path, default=RESULTS, help='folder holding runs.csv (default: results/)')
    x = sub.add_parser('exact', help=f'work out the proven shortest route for scenarios up to {EXACT_MAX_STOPS} stops')
    x.add_argument('--results', type=Path, default=RESULTS)
    a = p.parse_args()
    if a.step == 'generate':
        generate(a.osrm.rstrip('/'), a.pbf, a.out)
    elif a.step == 'solve':
        solve(a.engine, a.out, a.only, a.methods)
    elif a.step == 'exact':
        exact(a.results)
    else:
        report(a.results)


if __name__ == '__main__':
    main()
