import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const base = process.argv[2] ?? 'http://localhost:4321';
const outDir = path.resolve('.artifacts/m2');
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'msedge' });

for (const id of ['bh-2008', 'bh-2024']) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1100 }, colorScheme: 'light' });
  const page = await context.newPage();
  await page.goto(`${base}/buffett/letters/${id}/`, { waitUntil: 'networkidle' });
  await page.locator('.mode-button[data-mode="side"]').click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(outDir, `${id}-reader-desktop-side-light.png`), fullPage: false });
  const table = page.locator('.para-row[data-type="table"]').first();
  await table.scrollIntoViewIfNeeded();
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(outDir, `${id}-reader-table-side-light.png`), fullPage: false });
  await page.locator('.para-row[data-type="table"] .table-text').evaluateAll((nodes) => {
    for (const node of nodes) node.scrollLeft = 520;
  });
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(outDir, `${id}-reader-table-numbers-side-light.png`), fullPage: false });
  console.log(id, 'captured');
  await context.close();
}
await browser.close();
