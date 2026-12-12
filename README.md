# Nextbike Router

The nearest bike on the map is not always the quickest one to reach by road. I built an Android route planner for my own bike-share service shifts in Berlin. A stop might need a battery, an inspection or space in the van. That changes which stop makes sense next.

[Try the shift walkthrough](https://brookewhatnall.com/router/#stage) · [Compare two routes](https://brookewhatnall.github.io/nextbike-router-showcase/site/) · [Read the engineering case study](docs/CASE-STUDY.md)

[![Android demo showing station balances, a stop preview and the map](assets/cover.jpg)](https://brookewhatnall.com/router/)

## Two ways to try it

**Plan a shift.** In the [browser walkthrough](https://brookewhatnall.com/router/), choose **Plan battery swaps**. Follow the next stop, then try changing the order. The [Android screenshots](WALKTHROUGH.md) and [short presentation](assets/nextbike-router-presentation.pdf) show the original mobile interface with fictional records.

**Test one decision.** The smaller [route simulator](https://brookewhatnall.github.io/nextbike-router-showcase/site/) in this repository gives you six bikes. Should they all go to the station with the largest shortfall, or should you fill two closer stations? Switch the rule, compare the route and undo a drop. The roads and times in this example are invented.

![Nearby-first allocation across two stations](docs/screenshots/route-comparison.png)

## What I tested

On one set of 30 fictional stops, the route planner reduced estimated driving time from 72.6 to 57.2 minutes compared with choosing the nearest bike by straight-line distance. The [comparison](docs/CASE-STUDY.md#what-the-android-planner-was-tested-against) uses road travel estimates. It does not measure a working shift.

I chose the requirements, tested the app on shift and decided which changes to ship. AI coding assistants helped me implement and review the software. This is an independent project with no operator endorsement. The Android source and live integrations are private.

## Run the demo

```sh
python3 -m http.server 18473 --bind 127.0.0.1 --directory site
```

Open <http://127.0.0.1:18473/>. No install or account is needed to run the site. Select a station pin to read its count and target. Keep six bikes in the van and switch between **Fill biggest gaps first** and **Fill nearby first** to compare the stops and travel time. Record a drop, then undo it to restore the station count and van load.

[Engineering case study](docs/CASE-STUDY.md) · [Phone-width screenshot](docs/screenshots/mobile.png)

## Run the tests

Stop the manual server first. Playwright starts its own loopback server and blocks off-origin requests during tests.

```sh
npm ci
npx playwright install chromium
npm test
npm run test:planner
CAPTURE=1 npm test
```

Set `CHROMIUM_PATH` to an existing Chromium executable to use that instead of installing one. `CAPTURE=1` refreshes the screenshots from real Chromium sessions.

The schematic and all data are fictional. The browser does not open directions, connect to a fleet service or persist a shift. This checkout does not contain the Android app, an APK or private app source. The pin drawing and bike mark come from the earlier web demo. The route preview uses a small fictional graph and a heuristic, not the Android production planner.
Android basemap © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Protomaps](https://protomaps.com/).
