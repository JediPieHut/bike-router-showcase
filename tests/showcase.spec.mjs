import { expect, test } from '@playwright/test';

let problems;
test.beforeEach(async ({ page }) => {
  problems = [];
  page.on('pageerror', error => problems.push(error.message));
  page.on('console', message => { if (message.type() === 'error') problems.push(message.text()); });
  page.on('response', response => { if (response.status() >= 400) problems.push(`${response.status()} ${response.url()}`); });
  await page.route('**/*', route => {
    if (new URL(route.request().url()).origin === 'http://127.0.0.1:18473') return route.continue();
    problems.push(`External request: ${route.request().url()}`);
    return route.abort();
  });
  await page.goto('/');
});
test.afterEach(() => expect(problems).toEqual([]));

const load = page => page.getByLabel('Bikes in van');
const plan = page => page.getByRole('region', { name: 'Route preview' });
const map = page => page.getByRole('region', { name: 'Station map' });
const station = (page, name) => map(page).getByRole('button', { name: new RegExp(name) });

test('distinguish the Nextbike Router exercise from the original walkthrough and film', async ({ page }) => {
  await expect(page).toHaveTitle('Nextbike Router | Compare two delivery routes');
  await expect(page.getByRole('link', {name:'Try Nextbike Router'})).toHaveAttribute('href','https://brookewhatnall.com/router/');
  await expect(page.getByRole('link', {name:'Watch the video'}).first()).toHaveAttribute('href','https://brookewhatnall.com/router/#videoSlot');
});

test('inspect a station count and its target using the keyboard', async ({ page }) => {
  const pin = station(page, 'Beacon Steps');
  await pin.focus();
  await page.keyboard.press('Enter');
  await expect(pin).toBeFocused();
  await expect(pin).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByTestId('station-count')).toHaveText('7 / 5');
  await expect(page.getByTestId('station-balance')).toHaveText('2 above target');
});

test('reallocate the same van load under a different rule', async ({ page }) => {
  await expect(plan(page).getByRole('listitem')).toHaveText([/Mill Gate.*Drop 6/]);
  await expect(page.locator('#drive-time')).toHaveText('16 min');
  await expect(page.getByTestId('route-line')).toHaveAttribute('points', '108,342 267,342 441,342 441,244 648,244 648,124');
  await page.getByLabel('Fill nearby first').check();
  await expect(plan(page).getByRole('listitem')).toHaveText([/Lark Square.*Drop 4/, /Ferry Yard.*Drop 2/]);
  await expect(page.getByTestId('route-line')).toHaveAttribute('points', '108,342 267,342 441,342');
  await expect(page.locator('#drive-time')).toHaveText('7 min');
  await expect(page.getByTestId('planned-total')).toHaveText('6');
  if (process.env.CAPTURE) {
    await page.setViewportSize({ width: 1440, height: 1180 });
    await page.screenshot({path: 'docs/screenshots/route-comparison.png', animations: 'disabled'});
  }
});

test('preview an empty van and reset the original scenario', async ({ page }) => {
  await load(page).selectOption('0');
  await expect(plan(page)).toContainText('Load bikes to plan a route.');
  await expect(page.getByTestId('route-line')).not.toBeVisible();
  await expect(page.getByRole('button', { name: 'Record next drop' })).toBeDisabled();
  await page.getByRole('button', { name: 'Reset scenario' }).click();
  await expect(load(page)).toHaveValue('6');
  await expect(plan(page).getByRole('listitem')).toHaveCount(1);
});

test('record and undo a drop without altering fixture counts after reload', async ({ page }) => {
  await page.getByRole('button', { name: 'Record next drop' }).click();
  await expect(page.getByTestId('station-count')).toHaveText('7 / 10');
  await expect(page.getByTestId('van-remaining')).toHaveText('0');
  await expect(plan(page).getByRole('listitem')).toContainText('Dropped 6');
  await expect(page.getByRole('button', { name: 'Record next drop' })).toBeDisabled();
  await page.getByRole('button', { name: 'Undo drop' }).click();
  await expect(page.getByTestId('station-count')).toHaveText('1 / 10');
  await expect(page.getByTestId('van-remaining')).toHaveText('6');
  await page.getByRole('button', { name: 'Record next drop' }).click();
  await page.reload();
  await expect(page.getByTestId('station-count')).toHaveText('1 / 10');
});

test('wide view displays a real route and keeps excess bikes in the van', async ({ page }) => {
  await load(page).selectOption('20');
  await expect(page.getByTestId('planned-total')).toHaveText('17');
  await expect(plan(page).getByRole('listitem')).toHaveCount(3);
  await expect(page.getByTestId('route-line')).toBeVisible();
  const record = page.getByRole('button', { name: 'Record next drop' });
  for (let i = 0; i < 3; i++) await record.click();
  await expect(page.getByTestId('van-remaining')).toHaveText('3');
  await expect(record).toBeDisabled();
});

test('phone-width view can compare routes without horizontal scrolling', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel('Fill nearby first').check();
  await expect(plan(page).getByRole('listitem').first()).toContainText('Lark Square');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  if (process.env.CAPTURE) await page.screenshot({path: 'docs/screenshots/mobile.png', fullPage: true, animations: 'disabled'});
});
