# Nextbike Router: choosing the next stop

[Try the Android walkthrough](https://brookewhatnall.com/router/) · [Watch the video](https://brookewhatnall.com/router/#videoSlot) · [View the presentation (PDF)](../assets/nextbike-router-presentation.pdf)

A damaged bike can be just around the corner and still be the wrong one to pick up next. If my van is full, I need to drop a bike off first. By the time I get there, someone may have rented another bike on my list.

I built an Android app for my bike-share shifts in Berlin. It plans around the space in the van and checks whether the next bikes are still there. I used AI coding agents to help write and review the code. On shift I tested the route suggestions and decided what needed changing.

## What the Android planner was tested against

[The driving time comparison](https://brookewhatnall.com/router/#engine) uses 30 fictional stops on Berlin streets. Each route starts in the same place and ends at its last stop. I used the same set of road travel estimates from OSRM to compare all four routes.

| Ordering | Estimated driving time | Distance | Time spent planning |
|---|---:|---:|---:|
| Nearest by straight-line distance | 72.6 min | 32.0 km | Not timed |
| Router | 57.2 min | 24.5 km | 0.07 s |
| Router, longer search | 56.0 min | 24.0 km | 0.94 s |
| Google OR-Tools | 54.5 min | 23.3 km | 10 s |

On this run, spending nearly a second planning instead of 0.07 seconds saved another 1.2 minutes of estimated driving. If a bike moves, the route may need to change again before I reach it. That is why I tested how quickly the app could give me a new plan.

The ten-second OR-Tools search gives me a comparison, not a proven shortest route. Parking, time spent working on bikes and changes in traffic all affect a shift. I used the app at work, but I did not measure whole shifts in a controlled trial or test it across a team.

## Six bikes, three stations

The [station simulator](https://brookewhatnall.github.io/nextbike-router-showcase/site/) lets you try a different decision. Mill Gate has one bike and needs ten. Lark Square and Ferry Yard each need four more to reach their targets. You have six in the van.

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
