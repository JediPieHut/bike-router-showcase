// All map coordinates, names, inventories and edge weights are invented.
export const points = {
  van: [108, 342], lark: [267, 342], ferry: [441, 342], mill: [648, 124],
  beacon: [267, 124], orchard: [648, 342], west: [441, 124],
  westBridge: [441, 244], eastBridge: [648, 244],
};
export const roads = [
  ['van', 'lark', 3], ['lark', 'ferry', 4], ['lark', 'beacon', 5], ['beacon', 'west', 4],
  ['ferry', 'westBridge', 2], ['westBridge', 'west', 3], ['westBridge', 'eastBridge', 3],
  ['eastBridge', 'mill', 4], ['eastBridge', 'orchard', 3], ['ferry', 'orchard', 7],
];
export const stations = [
  { id: 'lark', name: 'Lark Square', current: 2, target: 6 },
  { id: 'ferry', name: 'Ferry Yard', current: 4, target: 8 },
  { id: 'mill', name: 'Mill Gate', current: 1, target: 10 },
  { id: 'beacon', name: 'Beacon Steps', current: 7, target: 5 },
  { id: 'orchard', name: 'Orchard Lane', current: 6, target: 6 },
];

// A small all-pairs shortest-path table also retains the geometry for the map.
const nodes = Object.keys(points);
const table = Object.fromEntries(nodes.map(a => [a, Object.fromEntries(nodes.map(b => [b,
  a === b ? { time: 0, path: [a] } : { time: Infinity, path: [] },
]))]));
for (const [a, b, weight] of roads) {
  table[a][b] = { time: weight, path: [a, b] };
  table[b][a] = { time: weight, path: [b, a] };
}
for (const via of nodes) for (const a of nodes) for (const b of nodes) {
  const left = table[a][via], right = table[via][b];
  if (left.time + right.time < table[a][b].time) {
    table[a][b] = { time: left.time + right.time, path: [...left.path, ...right.path.slice(1)] };
  }
}

function legs(stops) {
  return stops.map((stop, i) => table[stops[i - 1]?.id ?? 'van'][stop.id]);
}
const time = route => legs(route).reduce((sum, leg) => sum + leg.time, 0);
const byId = (a, b) => a.id.localeCompare(b.id);
const fromVan = (a, b) => table.van[a.id].time - table.van[b.id].time;

// Adapt the earlier web demo's nearest-neighbour seed and 2-opt pass.
// This is an open route: the start is fixed, the endpoint can change.
function orderStops(selected) {
  const left = selected.slice();
  let result = [], from = 'van';
  while (left.length) {
    left.sort((a, b) => table[from][a.id].time - table[from][b.id].time || byId(a, b));
    const next = left.shift();
    result.push(next);
    from = next.id;
  }
  for (;;) {
    let best = result, bestTime = time(result);
    for (let a = 0; a < result.length - 1; a++) for (let b = a + 1; b < result.length; b++) {
      const trial = [...result.slice(0, a), ...result.slice(a, b + 1).reverse(), ...result.slice(b + 1)];
      const trialTime = time(trial);
      if (trialTime < bestTime) { best = trial; bestTime = trialTime; }
    }
    if (best === result) return result;
    result = best;
  }
}

export function plan(load, policy) {
  let available = load;
  const candidates = stations.map(s => ({ ...s, gap: Math.max(0, s.target - s.current) }))
    .filter(s => s.gap > 0);
  candidates.sort((a, b) => (policy === 'gap' ? b.gap - a.gap : fromVan(a, b)) || byId(a, b));
  const selected = [];
  for (const station of candidates) {
    if (!available) break;
    const drop = Math.min(available, station.gap);
    available -= drop;
    selected.push({ ...station, drop });
  }
  const stops = orderStops(selected);
  return {
    stops, minutes: time(stops), total: load - available,
    path: legs(stops).flatMap(({ path }, i) => i ? path.slice(1) : path).map(node => points[node]),
  };
}
