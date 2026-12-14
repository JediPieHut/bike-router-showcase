# Stop-ordering benchmark

This compares ways to order a list of stops for one van: two nearest-first rules, the Bike Router planner (quick and thorough settings) and Google OR-Tools with two time limits. It runs on 45 fictional scenarios with fixed seeds. The layouts and road times are saved here, so anyone can check every route.

All data here is made up. The stops are random points in central Berlin, snapped to real roads. No real bikes, stations, jobs or shift records are used.

![Less estimated driving than nearest-first, by stop count](results/chart.svg)

## Results

Median across all 45 scenarios, with the range in brackets. Driving time is OSRM's estimate for a car on empty roads, from the start to the last stop. It is not a timed drive and leaves out parking, traffic and time spent at each stop.

| Method | Driving time, min | Less driving than nearest-first | Longer than OR-Tools (10 s) | Planning time, s |
| --- | ---: | ---: | ---: | ---: |
| Nearest-first (straight line) | 73.1 (33.8 to 120.4) | · | 19.9% (7.0 to 42.0) | 0.001 or less |
| Nearest-first (road time) | 72.7 (32.6 to 111.8) | 1.5% (-16.6 to 16.5) | 18.6% (4.7 to 41.1) | 0.001 or less |
| Router, quick | 67.0 (31.4 to 109.5) | 6.9% (-3.1 to 18.8) | 10.2% (0.0 to 22.6) | 0.052 (0.002 to 0.084) |
| Router, thorough | 61.4 (30.8 to 100.2) | 13.3% (1.9 to 25.4) | 2.5% (0.0 to 9.6) | 0.88 (0.05 to 5.20) |
| OR-Tools, 1 s limit | 60.0 (30.8 to 94.3) | 15.6% (6.6 to 28.3) | 0.0% (0.0 to 4.5) | 1.00 (1.00 to 1.07) |
| OR-Tools, 10 s limit | 60.0 (30.8 to 93.5) | 16.6% (6.6 to 29.6) | · | 10.00 (10.00 to 10.08) |

"Nearest-first" in the percentage column always means the straight-line rule. Percentages are worked out per scenario and then summarised, so they do not follow from the driving-time column.

The quick Router setting beat straight-line nearest-first in 42 of 45 scenarios and the thorough setting in all 45. Neither Router setting beat OR-Tools at either time limit. The thorough setting matched the 10-second OR-Tools route in 10 scenarios and the quick setting in one.

OR-Tools with one second was already as good as with ten in all 30 scenarios with 15 or 30 stops. With 45 stops it was a median 2.4% behind. Given about the same time as the thorough Router setting, OR-Tools still found shorter routes.

Choosing the nearest stop by road time instead of straight-line distance made little difference on its own, and it was worse in 17 of the 45 scenarios. Most of the Router's gain comes from improving the route afterwards, not from using road data.

By stop count, median:

| Stops | Quick: less than nearest-first | Quick: longer than OR-Tools | Thorough: less than nearest-first | Thorough: longer than OR-Tools | Thorough planning time |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 15 | 6.8% | 2.6% | 8.8% | 0.0% | 0.08 s |
| 30 | 10.0% | 7.6% | 15.3% | 2.5% | 0.88 s |
| 45 | 6.8% | 15.5% | 13.4% | 6.7% | 4.30 s |

The quick setting stops after 4,000 route checks. It hit that limit in all 15 of the 45-stop scenarios and 7 of the 30-stop ones, which matches its gap to OR-Tools growing with the number of stops. The thorough setting allows 20,000 checks from each starting route and hit that in 20 scenarios, all with 30 or 45 stops.

### Against the proven shortest route

With 15 stops the shortest possible route can be worked out exactly (`run_benchmark.py exact`, the Held-Karp method). Both OR-Tools runs found it in all 15 scenarios. The thorough Router setting found it in 9 and was a median 0.0% longer (up to 5.1%). The quick setting found it once and was a median 2.6% longer (up to 16.6%).

Full tables for each group are in [results/summary.md](results/summary.md). Every route is in [results/runs.csv](results/runs.csv).

The original 30-stop example in the [case study](../docs/CASE-STUDY.md#how-i-tested-the-stop-order-desktop-benchmark) (72.6 minutes down to 57.2, about 21% less) used a different layout taken from the demo. The quick Router setting did not save that much in any of these 45 random scenarios, so treat that example as a good case rather than a typical one.

## Setup

| | |
| --- | --- |
| Machine | Intel Core i5-8500 (6 cores), 14 GB RAM, Ubuntu 26.04, Linux 7.0 |
| Python | 3.12.16 |
| OR-Tools | 9.14.6206 |
| OSRM | 26.10.0, car profile, MLD, run locally |
| Map data | Geofabrik Berlin extract, OpenStreetMap data up to 8 December 2026 (replication timestamp 2026-12-08T21:21:32Z). Its SHA-256 is saved in the scenario file. |
| Run date | 14 December 2026 |

The methods ran one at a time, one scenario after another. Planning times will differ on other hardware.

## How the scenarios are made

- Area: the same 2.8 by 2.8 km box in Mitte and Prenzlauer Berg as the original example, latitude 52.521749 to 52.546549 and longitude 13.391385 to 13.432239.
- Stops: 15 scenarios each with 15, 30 and 45 stops, plus a start point for the van. Seeds run from 20270100 to 20270144, one per scenario.
- Points: each point is drawn uniformly from the box with Python's `random.Random(seed)`, then snapped to the nearest drivable road with OSRM. A point is kept only if it is within 25 m of a road and at least 120 m from every other point in that scenario.
- Road matrix: one OSRM table request per scenario gives driving seconds and metres between every pair of points. The matrix is directed, so one-way streets count.

Uniform random points are a simplification. Real bike positions are not spread evenly, and a real shift list is chosen for reasons this does not model.

## How the methods are run

Every method starts at the same point, visits every stop once and finishes at its last stop. Every route is scored on driving seconds from the same saved matrix.

- Nearest-first (straight line): from where the van is, go to the closest remaining stop by straight-line distance. This is the simple rule the original example compared against.
- Nearest-first (road time): the same rule, but closest means the shortest driving time on the road matrix.
- Router, quick: the quick setting of the Bike Router planner. It starts from the nearest-by-road route and improves it with local moves, up to 4,000 route checks. It minimises driving seconds and uses metres only to break ties.
- Router, thorough: the longer setting. It also builds routes from up to 12 other first stops, improves each one, keeps the best and then tries moving groups of stops.
- OR-Tools: Google OR-Tools routing with `PATH_CHEAPEST_ARC` for the first route and `GUIDED_LOCAL_SEARCH` after that, single-threaded. Every scenario runs twice, once with a 1-second and once with a 10-second time limit, the same limits for every run. Travel times are passed in tenths of a second, matching OSRM's precision. A dummy end point with zero-cost arcs lets the route end at any stop.

Planning time is wall-clock time for the ordering call only. It does not include the OSRM request, the app or the phone.

## Run it

From this folder, with Python 3.12:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B -m unittest -v
.venv/bin/python -B run_benchmark.py report
.venv/bin/python -B run_benchmark.py solve
.venv/bin/python -B run_benchmark.py report --results rerun
```

The first `report` checks every published route in `results/` against its matrix and rebuilds the summary, the tables and the chart. It needs only the standard library. `solve` runs both nearest-first rules and both OR-Tools runs on the saved scenarios in about nine minutes and writes to `rerun/`, so the published results stay as they are. The last command summarises your own run. `run_benchmark.py exact` works out the proven shortest routes for the 15-stop scenarios in a few seconds.

The scenario file is already here. Fixed seeds and the recorded map extract let you draw the scenarios again, but you need an OSRM server built from that same extract:

```sh
OSRM_VERSION=26.10.0 python3 run_benchmark.py generate --osrm http://127.0.0.1:5000 --pbf berlin-latest.osm.pbf --out scenarios-again.json.gz
```

Two runs against the same map data gave the same scenario data. Geofabrik does not keep old daily extracts for long, and a newer extract will move some points and change some travel times.

## What you can and cannot check

The Bike Router app and its planner code are private, so the Router routes cannot be regenerated from this repository. They are saved in `results/runs.csv`, and `report` and the tests recalculate every one of them from the published matrices. You can check that each Router route visits every stop once and takes the time shown, and you can rerun the other methods yourself. Running the Router columns needs the private planner: `run_benchmark.py solve --engine <folder>`.

The planner code used here is the same stop-ordering code that produced the original 30-stop example. It is a Python planner, not the Android app itself. Running both Router settings again on all 45 scenarios gave the same 90 routes. OR-Tools stops on a clock, so its routes can vary a little between machines.

## Files

| File | What it holds |
| --- | --- |
| `run_benchmark.py` | Scenario generator, solvers, exact check, summary and chart |
| `scenarios.json.gz` | 45 scenarios: seeds, snapped points and both road matrices, plus OSRM and map details |
| `results/runs.csv` | One row per scenario and method: route, driving seconds, metres and planning time |
| `results/exact.json` | Proven shortest driving time for each 15-stop scenario, in seconds |
| `results/summary.json`, `results/summary.md` | Medians and ranges, overall, by stop count and against the shortest route |
| `results/machine.json` | Machine, versions and both OR-Tools time limits |
| `results/chart.svg` | The chart above |
| `test_benchmark.py` | Checks on the scenario file, the scoring, the exact solver and the saved routes |

Road data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), routed with [OSRM](https://project-osrm.org/).

[Back to Bike Router](https://jedipiehut.com/router/)
