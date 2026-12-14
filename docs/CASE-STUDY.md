# Bike Router: choosing the next stop

[Try the Android walkthrough](https://brookewhatnall.com/router/) · [Watch the video](https://brookewhatnall.com/router/#videoSlot) · [View the presentation (PDF)](../assets/bike-router-presentation.pdf)

A damaged bike can be just around the corner and still be the wrong one to pick up next. If my van is full, I need to drop a bike off first. By the time I get there, someone may have rented another bike on my list.

I built an Android app for my bike-share shifts in Berlin. It plans around the space in the van and checks whether the bikes at upcoming stops are still there. I used AI coding agents to help write and review the code. On shift I tested the route suggestions and decided what needed changing.

## What the Android planner was tested against

Over several shifts I managed 50 battery swaps in six hours, where 50 in an eight-hour shift used to be a struggle. That is about 25% less time, by my own count. It is not a controlled trial.

To test the route order on its own, I ran the app’s Python stop-ordering code on a desktop, not the Android app itself. It planned 45 made-up layouts in Prenzlauer Berg and Mitte, 15 each with 15, 30 and 45 stops. OSRM estimated the driving time along Berlin roads, and every route started in the same place and ended at its last stop. The planner has a quick and a thorough setting. A standard battery-swap route in the app uses the quick one, and pickup routes use the thorough one.

Median across the 45 layouts, with the range in brackets:

| Ordering | Less estimated driving than nearest bike first | Longer than OR-Tools (10 s) | Time spent planning |
|---|---:|---:|---:|
| Router, quick (battery swaps) | 6.9% (−3.1% to 18.8%) | 10.2% (0% to 22.6%) | 0.05 s |
| Router, thorough (pickups) | 13.3% (1.9% to 25.4%) | 2.5% (0% to 9.6%) | 0.88 s |
| Google OR-Tools, 1 s limit | 15.6% (6.6% to 28.3%) | 0.0% (0% to 4.5%) | 1 s |
| Google OR-Tools, 10 s limit | 16.6% (6.6% to 29.6%) | · | 10 s |

The quick setting stops after 4,000 route checks, and with 45 stops it fell a median 15.5% behind OR-Tools. OR-Tools with a one-second limit beat both settings, so the next step is trying it inside the planner. If a bike moves, the route may need to change again before I reach it. That is why I tested how quickly the app could give me a new plan.

An earlier single comparison on 30 stops (72.6 minutes down to 57.2) was one layout, and a good one for the planner. The [benchmark README](../benchmark/README.md) has the method, versions, script and every route.

Parking, time spent working on bikes and changes in traffic all affect a shift. I used the app at work, but I did not measure whole shifts in a controlled trial or test it across a team.

## Six bikes, three stations

The [station simulator](https://jedipiehut.github.io/bike-router-showcase/site/) lets you try a different decision. Mill Gate has one bike and needs ten. Lark Square and Ferry Yard each need four more to reach their targets. You have six in the van.

| Allocation rule | Drops | Simulated driving time |
| --- | --- | ---: |
| Fill biggest gaps first | 6 at Mill Gate | 16 min |
| Fill nearby first | 4 at Lark Square, 2 at Ferry Yard | 7 min |

The shorter route leaves Mill Gate with just one bike. The longer route takes all six bikes to Mill Gate and leaves both nearby stations short. Try changing the van load to ten. Both routes now take 16 minutes, but the bikes still end up in different places.

## How the simulator works

I used a fictional district so you can change the plan without contacting a map or fleet service. The simulator borrows the pins and bike symbol from the full demo. Its roads and travel times are invented. It runs locally and cannot give directions.

[The planner](../site/plan.mjs) makes two decisions in order:

1. **Which stations get bikes?** It skips stations that have enough, then ranks the rest by shortfall or by travel time from the van’s starting point. Each station gets only what it needs, up to the number of bikes left in the van.
2. **In what order?** The planner starts with the nearest selected station, then picks the nearest remaining one at each stop. It tries reversing sections of the route and keeps changes that save time. This is called 2-opt. It can improve a route without finding the best possible one.

A table stores the shortest path and travel time between each pair of points. The orange line and the total minutes use the same paths. If the line passes a station, check the stop list to see whether you actually have a delivery there.

Record a drop and the station gains exactly the number of bikes the van loses. The controls lock so you cannot accidentally move that delivery to a different station. Undo the drops to change the plan, or reset to start again.

## What changes with two drivers?

A single driver can undo a stop locally. With two drivers, both could choose the same job from an old map. I would give each stop a time-limited assignment and check its latest state before recording a change. An offline update that conflicts with a colleague’s update should go to review. The simulator does not implement dispatch across drivers.
