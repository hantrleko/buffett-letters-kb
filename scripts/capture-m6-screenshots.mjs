import { chromium } from 'playwright';
import fs from 'node:fs';

const base = process.argv[2] ?? 'http://localhost:4321';
const outdir = '.artifacts/m6';
fs.mkdirSync(outdir, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'msedge' });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const page = await context.newPage();

for (const [id, anchor] of [['bh-2008', 'bh-2008-p004'], ['bh-1996', 'bh-1996-p001']]) {
  await page.goto(`${base}/buffett/letters/${id}/`, { waitUntil: 'networkidle' });
  await page.evaluate(() => {
    localStorage.setItem('reader-mode', 'side');
    window.scrollTo(0, 0);
  });
  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  await page.locator(`[data-pid="${anchor}"]`).scrollIntoViewIfNeeded();
  await page.waitForTimeout(250);
  await page.screenshot({ path: `${outdir}/${id}-side.png` });
}

await context.close();
await browser.close();
console.log(`captured ${outdir}`);
