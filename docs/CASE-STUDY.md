# Engineering case study: station counts and the next stop

A station’s count has little meaning without a target. Six bikes can be enough at one station and a shortfall at another. I built an Android app for my shifts in Berlin around decisions like this: check the map, compare count with target, preview the next stop, then hand the stop to a navigation app. I set the requirements, tested on shift and decided what shipped. AI coding agents helped write and review the software.

## What the Android planner was tested against

[The original demonstration](https://brookewhatnall.com/router/#engine) compares four ways to order the same 30 fictional stops on Berlin streets. Each run starts in the same place and finishes at its last stop. One OSRM road travel matrix scores every ordering. The times below come from that recorded run, not the small simulator in this repository.

| Ordering | Estimated driving time | Distance | Time spent planning |
|---|---:|---:|---:|
| Nearest by straight-line distance | 72.6 min | 32.0 km | Not timed |
| Router | 57.2 min | 24.5 km | 0.07 s |
| Router, longer search | 56.0 min | 24.0 km | 0.94 s |
| Google OR-Tools | 54.5 min | 23.3 km | 10 s |

The faster Router setting gave up 1.2 minutes of estimated driving time compared with its longer search. That matters when the driver has to replan because a bike has moved. The OR-Tools run is a point of comparison, not proof of an optimum. The table excludes parking, service time and traffic changes.

## One decision you can try

The browser demo isolates a drop-off run. Mill Gate has 1 bike against a target of 10. Lark Square has 2 against a target of 6, and Ferry Yard has 4 against a target of 8. With six bikes in the van, the two allocation rules give different answers:

| Allocation rule | Drops | Travel time in the fixture |
| --- | --- | ---: |
| Fill biggest gaps first | 6 at Mill Gate | 16 min |
| Fill nearby first | 4 at Lark Square, 2 at Ferry Yard | 7 min |

The 7-minute route leaves Mill Gate untouched. The 16-minute route reduces Mill Gate’s gap but leaves the two nearer stations as they were. These times are sums of invented road weights, not scraped driving times or an efficiency benchmark. At ten bikes both plans take 16 fictional minutes, but still allocate the bikes differently.

## How the preview works

[`plan.mjs`](../site/plan.mjs) contains the fixture, including the road graph. A shortest-path table stores both a cost and a path for each pair of nodes. The allocation pass excludes stations at or above target and caps each drop at the smaller of the remaining load and the station’s shortfall. **Fill nearby first** compares each station’s cost from the starting van position. After allocation, nearest-neighbour gives a visit order and a 2-opt pass tries reversals that lower the open-route cost. The route starts at the van and ends at the last stop. The heuristic does not guarantee a globally optimal allocation or route.

The orange route line is built from the same legs that produce its total. The stop list makes the sequence explicit, even when the line passes through another station without stopping. Recording a drop changes the displayed station and van counts together. The simulator freezes the starting plan after the first drop so changing a control cannot move a recorded delivery to another stop. Undo restores the previous state. Reset or reload returns to the fixture.

## Why a separate browser demo

The earlier browser reproduction already had an interactive tour, route previews and a shared pin style. This version keeps its bike mark, station pins and routing approach, then replaces its data and map dependencies with a made-up district. The static site can run on a laptop without sending requests to a map or routing service. It contains no production code, worker identities, operational records or directions. The original Android workflow and the earlier web reproduction are distinct from this simulator.

## What changed on shift

I used the app on my own shifts to choose the next stop and revise the route as conditions changed. The 30-stop comparison measures estimated driving time only. I did not run a controlled study of full shifts or measure a team-wide result.

## What changes with two drivers?

A single driver can undo a stop locally. With two drivers, both could choose the same job from an old map. I would give each stop a time-limited assignment and check its latest state before recording a change. An offline update that conflicts with a colleague’s update should go to review. The simulator does not implement dispatch across drivers.