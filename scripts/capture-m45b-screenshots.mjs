import { chromium } from 'playwright';
import fs from 'node:fs';

const base = process.argv[2] ?? 'http://localhost:4321';
const outdir = '.artifacts/m45b';
fs.mkdirSync(outdir, { recursive: true });
const browser = await chromium.launch({ headless: true, channel: 'msedge' });
const desktop = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const page = await desktop.newPage();

await page.goto(`${base}/buffett/graph/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);
await page.screenshot({ path: `${outdir}/graph-default.png` });
await page.locator('#graph-search').fill('护城河');
await page.waitForTimeout(900);
await page.screenshot({ path: `${outdir}/graph-search-moat.png` });

await page.goto(`${base}/buffett/letters/bh-1987/#bh-1987-p060`, { waitUntil: 'networkidle' });
const row = page.locator('[data-pid="bh-1987-p060"]');
await row.scrollIntoViewIfNeeded();
await row.hover();
await row.locator('.highlight-menu > .action-toggle').click();
await page.waitForTimeout(250);
await page.screenshot({ path: `${outdir}/reader-desktop-side.png` });

await page.goto(`${base}/cards/`, { waitUntil: 'networkidle' });
await page.waitForTimeout(500);
await page.screenshot({ path: `${outdir}/cards-front.png` });
await page.locator('#card-front').click();
await page.waitForTimeout(750);
await page.screenshot({ path: `${outdir}/cards-back.png` });
await desktop.close();

const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
const mp = await mobile.newPage();
await mp.goto(`${base}/buffett/letters/bh-1987/`, { waitUntil: 'networkidle' });
await mp.waitForTimeout(500);
await mp.screenshot({ path: `${outdir}/reader-mobile-nav-collapsed.png` });
await mp.locator('.nav-toggle').click();
await mp.waitForTimeout(250);
await mp.screenshot({ path: `${outdir}/reader-mobile-nav-open.png` });
await mobile.close();
await browser.close();
console.log(`captured ${outdir}`);
