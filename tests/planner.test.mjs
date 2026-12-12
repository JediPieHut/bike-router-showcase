import assert from 'node:assert/strict';
import { test } from 'node:test';
import { plan, points, roads, stations } from '../site/plan.mjs';

const weights = new Map(roads.flatMap(([a, b, weight]) => [[`${points[a]}|${points[b]}`, weight], [`${points[b]}|${points[a]}`, weight]]));
function pathTime(path) {
  return path.slice(1).reduce((sum, point, i) => {
    const weight = weights.get(`${path[i]}|${point}`);
    assert.ok(weight > 0, 'every displayed segment exists on the fictional graph');
    return sum + weight;
  }, 0);
}

test('all supported loads conserve inventory and only fill gaps', () => {
  for (const policy of ['gap', 'near']) for (const load of [0, 3, 6, 10, 14, 20]) {
    const result = plan(load, policy);
    assert.equal(result.stops.reduce((sum, s) => sum + s.drop, 0), Math.min(17, load));
    assert.equal(result.total, Math.min(17, load));
    assert.equal(new Set(result.stops.map(s => s.id)).size, result.stops.length);
    for (const stop of result.stops) {
      const station = stations.find(s => s.id === stop.id);
      assert.ok(stop.drop > 0);
      assert.ok(station.current + stop.drop <= station.target);
    }
  }
});

test('the polyline follows the graph and its segment costs add up to the preview', () => {
  for (const policy of ['gap', 'near']) for (const load of [3, 6, 10, 14, 20]) {
    const result = plan(load, policy);
    assert.deepEqual(result.path[0], points.van);
    assert.deepEqual(result.path.at(-1), points[result.stops.at(-1).id]);
    assert.equal(pathTime(result.path), result.minutes);
  }
});

test('a policy switch can change allocation even when drive time is tied', () => {
  const gap = plan(10, 'gap'), near = plan(10, 'near');
  assert.equal(gap.minutes, near.minutes);
  assert.deepEqual(gap.stops.map(({ id, drop }) => [id, drop]), [['ferry', 1], ['mill', 9]]);
  assert.deepEqual(near.stops.map(({ id, drop }) => [id, drop]), [['lark', 4], ['ferry', 4], ['mill', 2]]);
});
