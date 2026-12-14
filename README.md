# Bike Router

[Interactive demo](https://brookewhatnall.com/router/) and [video](https://brookewhatnall.com/router/#videoSlot), with fictional bikes in Prenzlauer Berg.

I built this Android route planner for my own bike-share service shifts. When the van is full, a nearby pickup has to wait until a delivery frees space. A bike can be rented while I am driving to it. I use AI coding agents, choose what to build and test it on shift. Within two weeks I was using a prototype daily.

[View the presentation (PDF)](assets/bike-router-presentation.pdf) · [See the Android screenshots](WALKTHROUGH.md) · [Read the case study](docs/CASE-STUDY.md)

[![Android demo showing station balances, a stop preview and the map](assets/cover.jpg)](https://brookewhatnall.com/router/)

## Try a battery swap

Open the [guided tour](https://brookewhatnall.com/router/#stage) and choose **Plan battery swaps**. On a phone, tap **Tour** first. Follow the van to the next stop, then hold a pin to change the order. The demo uses fictional bikes and the same map style as the Android app.

The last part of the video shows an idea for forecasting demand. I have not built or tested that part.

## How much difference does the order make?

On one set of 30 fictional stops, choosing the nearest bike by straight-line distance meant 72.6 minutes of estimated driving. Bike Router planned a route of 57.2 minutes in 0.07 seconds. The [comparison](docs/CASE-STUDY.md#what-the-android-planner-was-tested-against) measures driving time, not the length of a shift. It was also one layout, and a good one for the planner.

## Rerun on 45 random layouts

I reran the comparison on 45 made-up layouts in the same part of Berlin, 15 each with 15, 30 and 45 stops. It runs the app’s Python stop-ordering code on a desktop, not the Android app itself. A standard battery-swap route in the app uses the quick setting, and pickup routes use the thorough one. The layouts and road times are saved, so anyone can check every route. Median across all 45, with the range in brackets:

| | Less driving than nearest-first | Longer than OR-Tools (10 s) | Planning time |
| --- | ---: | ---: | ---: |
| Router, quick | 6.9% (-3.1% to 18.8%) | 10.2% (0% to 22.6%) | 0.05 s |
| Router, thorough | 13.3% (1.9% to 25.4%) | 2.5% (0% to 9.6%) | 0.9 s (up to 5.2 s) |
| OR-Tools, 1 s limit | 15.6% (6.6% to 28.3%) | 0.0% (0% to 4.5%) | 1 s |
| OR-Tools, 10 s limit | 16.6% (6.6% to 29.6%) | · | 10 s |

![Less estimated driving than nearest-first in each of the 45 layouts](benchmark/results/chart.svg)

The quick setting is the weak spot. It stops after 4,000 route checks, and with 45 stops it ends up a median 15.5% behind OR-Tools. The thorough setting brings that down to 6.7% in about four seconds. OR-Tools with a one-second limit did better than both Router settings. These are OSRM driving estimates on fictional stops, not timed shifts.

[Method, versions and script](benchmark/README.md) · [Every route (CSV)](benchmark/results/runs.csv)

## Compare two deliveries

The [station simulator](https://jedipiehut.github.io/bike-router-showcase/site/) in this repository gives you six bikes. Do you take them all to the station that needs nine, or split them between two closer stations?

Switch between **Fill biggest gaps first** and **Fill nearby first**. Record a drop and watch the station count and van load change together. Undo the drop to try the other route.

![Nearby-first allocation across two stations](docs/screenshots/route-comparison.png)

[See the phone layout](docs/screenshots/mobile.png)

## Run the simulator locally

```sh
python3 -m http.server 18473 --bind 127.0.0.1 --directory site
```

Open <http://127.0.0.1:18473/> and select a station pin to compare its bike count with its target. The simulator runs without an account or a connection to a fleet service. Reloading clears your changes.

## Run the tests

Stop the manual server first. Playwright starts its own local server and blocks requests to other sites.

```sh
npm ci
npx playwright install chromium
npm test
npm run test:planner
CAPTURE=1 npm test
```

If you already have Chromium, set `CHROMIUM_PATH` to its executable instead of installing another copy. `CAPTURE=1` refreshes the screenshots.

## About the project

I built this independently. No bike-share operator endorses it.

The simulator uses the bike symbol and pins from the full demo. It has its own routing code, fictional roads and invented travel times. The Android source, APK and live integrations are private.

Android basemap © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Protomaps](https://protomaps.com/).
