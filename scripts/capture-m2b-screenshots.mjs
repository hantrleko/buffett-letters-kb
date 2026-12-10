import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const base = process.argv[2] ?? 'http://localhost:4321';
const outDir = path.resolve('.artifacts/m2b');
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'msedge' });

async function capture(id, pid, name) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1100 }, colorScheme: 'light' });
  const page = await context.newPage();
  await page.goto(`${base}/buffett/letters/${id}/`, { waitUntil: 'networkidle' });
  await page.locator('.mode-button[data-mode="side"]').click();
  await page.locator(`#${pid}`).scrollIntoViewIfNeeded();
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(outDir, name), fullPage: false });
  console.log(path.join(outDir, name));
  await context.close();
}

await capture('bh-1987', 'bh-1987-p060', 'bh-1987-p060-062-side.png');
await capture('bh-1987', 'bh-1987-p021', 'bh-1987-table-side.png');
await capture('bh-2024', 'bh-2024-p042', 'bh-2024-table-side.png');
await browser.close();
