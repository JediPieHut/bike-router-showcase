# Nextbike Router

[Interactive demo](https://brookewhatnall.com/router/) and [video](https://brookewhatnall.com/router/#videoSlot), with fictional bikes in Prenzlauer Berg.

I built this Android route planner for my own bike-share service shifts. When the van is full, a nearby pickup has to wait until a delivery frees space. A bike can be rented while I am driving to it. I use AI coding agents, choose what to build and test it on shift. Within two weeks I was using a prototype daily.

[View the presentation (PDF)](assets/nextbike-router-presentation.pdf) · [See the Android screenshots](WALKTHROUGH.md) · [Read the case study](docs/CASE-STUDY.md)

[![Android demo showing station balances, a stop preview and the map](assets/cover.jpg)](https://brookewhatnall.com/router/)

## Try a battery swap

Open the [guided tour](https://brookewhatnall.com/router/#stage) and choose **Plan battery swaps**. On a phone, tap **Tour** first. Follow the van to the next stop, then hold a pin to change the order. The demo uses fictional bikes and the same map style as the Android app.

The last part of the video shows an idea for forecasting demand. I have not built or tested that part.

## How much difference does the order make?

On the same 30 fictional stops, choosing the nearest bike by straight-line distance meant 72.6 minutes of estimated driving. Nextbike Router planned a route of 57.2 minutes in 0.07 seconds. The [comparison](docs/CASE-STUDY.md#what-the-android-planner-was-tested-against) measures driving time, not the length of a shift.

## Compare two deliveries

The [station simulator](https://jedipiehut.github.io/nextbike-router-showcase/site/) in this repository gives you six bikes. Do you take them all to the station that needs nine, or split them between two closer stations?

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

This is my own project and not an official Nextbike product.

The simulator uses the bike symbol and pins from the full demo. It has its own routing code, fictional roads and invented travel times. The Android source, APK and live integrations are private.

Android basemap © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Protomaps](https://protomaps.com/).
