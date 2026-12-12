import { plan, points, roads, stations } from './plan.mjs';

const $ = id => document.getElementById(id);
const start = { load: 6, policy: 'gap', selected: 'mill', done: 0 };
let state = { ...start };
const pinButtons = new Map();
const svgNS = 'http://www.w3.org/2000/svg';

for (const [a, b] of roads) {
  const line = document.createElementNS(svgNS, 'line');
  const [[x1, y1], [x2, y2]] = [points[a], points[b]];
  for (const [key, val] of Object.entries({ x1, y1, x2, y2 })) line.setAttribute(key, val);
  $('roads').append(line);
}
for (const station of stations) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'station-pin';
  const [x, y] = points[station.id];
  button.style.left = `${x / 8.4}%`;
  button.style.top = `${y / 4.8}%`;
  button.addEventListener('click', () => { state.selected = station.id; draw(); });
  pinButtons.set(station.id, button);
  $('pins').append(button);
}

const text = (id, value) => { $(id).textContent = value; };
const minutes = value => `${value} min`;
const bikes = value => `${value} ${value === 1 ? 'bike' : 'bikes'}`;
function balanceText(balance) {
  return balance === 0 ? 'At target' : `${Math.abs(balance)} ${balance < 0 ? 'below' : 'above'} target`;
}
function drawPin(button, station, current) {
  const { role, text: count, hollow, balance } = window.Pins.stationRole({ ...station, current });
  button.setAttribute('aria-label', `${station.name}, ${balanceText(balance).toLowerCase()}`);
  button.setAttribute('aria-pressed', String(state.selected === station.id));
  const key = `day|st|${role}|${count}|${Number(hollow)}`;
  if (button.dataset.image === key) return;
  const { image } = window.Pins.make(key);
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  canvas.setAttribute('aria-hidden', 'true');
  canvas.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(image.data), image.width, image.height), 0, 0);
  button.dataset.image = key;
  button.replaceChildren(canvas);
}
function stateReset(message) {
  state = { ...start };
  draw();
  text('announce', message);
}
function draw() {
  const route = plan(state.load, state.policy);
  const other = plan(state.load, state.policy === 'gap' ? 'near' : 'gap');
  const delivered = new Map(route.stops.slice(0, state.done).map(s => [s.id, s.drop]));
  const recorded = [...delivered.values()].reduce((sum, drop) => sum + drop, 0);
  const remaining = state.load - recorded;
  const selected = stations.find(s => s.id === state.selected);
  const current = selected.current + (delivered.get(selected.id) ?? 0);
  text('station-name', selected.name);
  text('station-count', `${current} / ${selected.target}`);
  text('station-balance', balanceText(current - selected.target));
  for (const station of stations) drawPin(pinButtons.get(station.id), station, station.current + (delivered.get(station.id) ?? 0));

  const line = $('route-line');
  line.setAttribute('points', route.path.map(point => point.join(',')).join(' '));
  line.style.visibility = route.path.length ? 'visible' : 'hidden';
  $('van').value = state.load;
  $('van').disabled = state.done > 0;
  for (const radio of document.querySelectorAll('input[name=policy]')) {
    radio.checked = radio.value === state.policy;
    radio.disabled = state.done > 0;
  }
  text('planned-total', route.total);
  text('van-remaining', remaining);
  text('drive-time', minutes(route.minutes));
  const otherLabel = state.policy === 'gap' ? 'Nearby first' : 'Biggest gaps first';
  text('comparison', state.done ? 'Undo all recorded drops or reset to change the plan.' :
    `Same load, ${otherLabel.toLowerCase()}: ${minutes(other.minutes)} across ${other.stops.length} ${other.stops.length === 1 ? 'stop' : 'stops'}.`);
  $('empty').hidden = route.stops.length > 0;
  $('stops').replaceChildren(...route.stops.map((stop, idx) => {
    const li = document.createElement('li');
    const button = document.createElement('button');
    const name = document.createElement('strong');
    const detail = document.createElement('span');
    button.type = 'button';
    button.dataset.station = stop.id;
    name.textContent = stop.name;
    detail.textContent = `${idx < state.done ? 'Dropped' : 'Drop'} ${bikes(stop.drop)}`;
    if (idx === state.done) li.dataset.next = 'true';
    button.append(name, detail);
    button.addEventListener('click', () => {
      state.selected = stop.id;
      draw();
      $('stops').querySelector(`[data-station="${stop.id}"]`).focus({ preventScroll: true });
    });
    li.append(button);
    return li;
  }));
  $('record').disabled = state.done === route.stops.length;
  $('undo').disabled = state.done === 0;
}
function replan(change) {
  // Controls are locked until the last recorded drop has been undone.
  if (state.done) return;
  Object.assign(state, change);
  const route = plan(state.load, state.policy);
  if (route.stops.length) state.selected = route.stops[0].id;
  draw();
  text('announce', `Planned ${bikes(route.total)} across ${route.stops.length} ${route.stops.length === 1 ? 'stop' : 'stops'}.`);
}
$('van').addEventListener('change', event => replan({ load: Number(event.target.value) }));
for (const radio of document.querySelectorAll('input[name=policy]')) {
  radio.addEventListener('change', () => replan({ policy: radio.value }));
}
$('record').addEventListener('click', () => {
  const { stops } = plan(state.load, state.policy);
  const stop = stops[state.done];
  if (!stop) return;
  state.done += 1;
  state.selected = stop.id;
  draw();
  if ($('record').disabled) $('undo').focus({ preventScroll: true });
  text('announce', `Recorded ${bikes(stop.drop)} at ${stop.name}.${state.done === stops.length ? ' Route complete.' : ''}`);
});
$('undo').addEventListener('click', () => {
  if (!state.done) return;
  const stop = plan(state.load, state.policy).stops[--state.done];
  state.selected = stop.id;
  draw();
  if ($('undo').disabled) $('record').focus({ preventScroll: true });
  text('announce', `Undid the drop at ${stop.name}.`);
});
$('reset').addEventListener('click', () => stateReset('Scenario reset.'));
draw();
