import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const base = process.argv[2] ?? 'http://localhost:4321';
const outDir = path.resolve('.artifacts/m3');
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'msedge' });

async function shot(url, name, width = 1440, height = 1100) {
  const context = await browser.newContext({ viewport: { width, height }, colorScheme: 'light' });
  const page = await context.newPage();
  await page.goto(`${base}${url}`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(outDir, name), fullPage: false });
  console.log(path.join(outDir, name));
  await context.close();
}

await shot('/buffett/concepts/', 'concepts-index-desktop.png');
await shot('/buffett/concepts/float/', 'float-detail-desktop.png');
await shot('/buffett/concepts/float/', 'float-detail-mobile.png', 390, 900);
await shot('/buffett/companies/apple/', 'apple-detail-desktop.png');
await shot('/', 'homepage-desktop.png');

const context = await browser.newContext({ viewport: { width: 1440, height: 1100 }, colorScheme: 'light' });
const page = await context.newPage();
await page.goto(`${base}/buffett/letters/bh-1987/`, { waitUntil: 'networkidle' });
await page.locator('.mode-button[data-mode="side"]').click();
const target = page.locator('#bh-1987-p060');
await target.scrollIntoViewIfNeeded();
await target.hover();
await page.waitForTimeout(250);
await page.screenshot({ path: path.join(outDir, 'bh-1987-reader-entity-chips.png'), fullPage: false });
console.log(path.join(outDir, 'bh-1987-reader-entity-chips.png'));
await context.close();
await browser.close();
