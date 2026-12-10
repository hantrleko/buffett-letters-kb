import { chromium } from 'playwright';
import fs from 'node:fs';

const base = process.argv[2] ?? 'http://localhost:4321';
const outdir = '.artifacts/m45';
fs.mkdirSync(outdir, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'msedge' });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const page = await context.newPage();
const shot = (name) => page.screenshot({ path: `${outdir}/${name}.png` });

await page.goto(`${base}/buffett/performance/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(900);
await shot('performance-light');
await page.locator('.theme-toggle').click();
await page.waitForTimeout(500);
await shot('performance-dark');
await page.locator('.theme-toggle').click();

await page.goto(`${base}/buffett/timeline/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(300);
await shot('timeline');

await page.goto(`${base}/buffett/graph/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(1800);
await shot('graph-default');
await page.locator('#graph-search').fill('浮存金');
await page.waitForTimeout(400);
await shot('graph-sidebar');

await page.keyboard.press('Control+K');
await page.locator('#modal-search-input').fill('浮存金');
await page.waitForSelector('.modal-hit', { timeout: 8000 });
await page.waitForTimeout(300);
await shot('search-modal');
await page.keyboard.press('Escape');

await page.goto(`${base}/notes/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(500);
await shot('notes-empty-state');

await page.goto(`${base}/paths/insurance-float/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(300);
await shot('path-insurance-float');

await page.goto(`${base}/cards/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(500);
await shot('cards-front');
await page.locator('#flip').click();
await page.waitForTimeout(300);
await shot('cards-back');

await page.goto(`${base}/buffett/letters/bh-1987/`, { waitUntil: 'networkidle' });
const row = page.locator('[data-pid="bh-1987-p060"]');
await row.scrollIntoViewIfNeeded();
await row.hover();
await row.locator('.hl-button[data-color="yellow"]').click();
await row.locator('.note-button').click();
await row.locator('.note-editor textarea').fill('保险浮存金是理解伯克希尔保险生意的关键。');
await row.locator('.note-editor textarea').dispatchEvent('change');
await page.waitForTimeout(500);
await row.screenshot({ path: `${outdir}/reader-highlighted-paragraph.png` });

await page.goto(`${base}/notes/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(500);
await shot('notes');
await context.close();

const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
const mp = await mobile.newPage();
await mp.goto(`${base}/buffett/graph/`, { waitUntil: 'networkidle' });
await mp.waitForTimeout(1800);
await mp.screenshot({ path: `${outdir}/graph-mobile.png` });
await mp.goto(`${base}/buffett/letters/bh-1987/#bh-1987-p060`, { waitUntil: 'networkidle' });
const mrow = mp.locator('[data-pid="bh-1987-p060"]');
await mrow.scrollIntoViewIfNeeded();
await mp.waitForTimeout(400);
await mp.screenshot({ path: `${outdir}/reader-actions-mobile.png` });
await mobile.close();
await browser.close();
console.log(`captured screenshots in ${outdir}`);
