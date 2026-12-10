import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from 'playwright';

const base = process.argv[2] ?? 'http://localhost:4321';
const browser = await chromium.launch({ headless: true, channel: 'msedge' });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
const page = await context.newPage();
const failures = [];
function assert(condition, message) {
  if (!condition) failures.push(message);
  console.log(`${condition ? 'PASS' : 'FAIL'} ${message}`);
}

try {
  await page.goto(`${base}/buffett/letters/bh-1987/`, { waitUntil: 'networkidle' });
  const row = page.locator('[data-pid="bh-1987-p060"]');
  await row.scrollIntoViewIfNeeded();
  await row.hover();
  await row.locator('.highlight-menu > .action-toggle').click();
  await row.locator('.hl-button[data-color="yellow"]').click();
  await row.hover();
  await row.locator('.note-button').click();
  await row.locator('.note-editor textarea').fill('E2E 浮存金笔记');
  await row.locator('.note-editor textarea').dispatchEvent('change');
  await page.waitForTimeout(300);
  await page.reload({ waitUntil: 'networkidle' });
  assert(await page.locator('[data-pid="bh-1987-p060"].hl-yellow').count() === 1, 'highlight persists after reload');
  assert((await page.locator('[data-pid="bh-1987-p060"] .note-editor textarea').inputValue()) === 'E2E 浮存金笔记', 'note persists after reload');

  await page.goto(`${base}/notes/`, { waitUntil: 'networkidle' });
  assert((await page.locator('body').textContent()).includes('E2E 浮存金笔记'), 'notes page contains note');
  const downloadPromise = page.waitForEvent('download');
  await page.locator('#export-json').click();
  const download = await downloadPromise;
  const downloadPath = path.join(os.tmpdir(), 'buffett-e2e-export.json');
  await download.saveAs(downloadPath);
  const exported = JSON.parse(fs.readFileSync(downloadPath, 'utf8'));
  assert(exported.highlights?.some((x) => x.pid === 'bh-1987-p060' && x.note === 'E2E 浮存金笔记'), 'exported JSON contains highlight record');

  await page.goto(`${base}/search/`, { waitUntil: 'networkidle' });
  await page.locator('#search-input').fill('浮存金');
  await page.waitForSelector('.search-hit a', { timeout: 10000 });
  assert(true, 'search for 浮存金 returns results');
  await page.locator('.search-hit a').first().click();
  await page.waitForLoadState('networkidle');
  assert(/#bh-\d{4}-p\d+/.test(page.url()), `search result navigates to #pid URL (${page.url()})`);

  await page.goto(`${base}/cards/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  const before = Number(await page.locator('#due-count').textContent());
  await page.locator('#flip').click();
  await page.waitForTimeout(650);
  await page.locator('#remember').click();
  await page.waitForTimeout(300);
  const after = Number(await page.locator('#due-count').textContent());
  assert(after === before - 1, `flashcard due count decreases (${before} -> ${after})`);

  await page.goto(`${base}/buffett/graph/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);
  const initial = await page.locator('#graph-count').textContent();
  await page.locator('#year-start').evaluate((el) => { el.value = '2010'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await page.waitForTimeout(300);
  const changed = await page.locator('#graph-count').textContent();
  assert(initial !== changed, `graph node count changes after year slider (${initial} -> ${changed})`);
} catch (error) {
  failures.push(String(error));
  console.error(error);
}

await browser.close();
if (failures.length) {
  console.error(`E2E FAILED: ${failures.length}`);
  for (const x of failures) console.error('-', x);
  process.exit(1);
}
console.log('E2E PASSED');
