import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const base = process.argv[2] ?? 'http://127.0.0.1:4321';
const outDir = path.resolve('.artifacts/m1');
fs.mkdirSync(outDir, { recursive: true });

const edgePath = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const launchOptions = fs.existsSync(edgePath) ? { headless: true, channel: 'msedge' } : { headless: true };
const browser = await chromium.launch(launchOptions);

async function capture(name, url, options = {}) {
  const {
    width = 1440,
    height = 1000,
    dark = false,
    mode,
    hash = '',
  } = options;
  const context = await browser.newContext({
    viewport: { width, height },
    colorScheme: dark ? 'dark' : 'light',
    deviceScaleFactor: 1,
  });
  if (dark) {
    await context.addInitScript(() => localStorage.setItem('buffett-theme', 'dark'));
  }
  const page = await context.newPage();
  await page.goto(base + url + hash, { waitUntil: 'networkidle' });
  if (mode) {
    await page.locator(`.mode-button[data-mode="${mode}"]`).click();
    await page.waitForFunction((wanted) => document.querySelector('.reader-shell')?.getAttribute('data-mode') === wanted, mode);
  }
  await page.waitForTimeout(hash ? 700 : 250);
  await page.screenshot({ path: path.join(outDir, name), fullPage: false });
  console.log(path.join(outDir, name));
  await context.close();
}

await capture('overview-desktop-light.png', '/buffett/letters/');
await capture('overview-mobile-light.png', '/buffett/letters/', { width: 390, height: 844 });
await capture('reader-desktop-side-light.png', '/buffett/letters/bh-1987/', { mode: 'side' });
await capture('reader-desktop-en-light.png', '/buffett/letters/bh-1987/', { mode: 'en' });
await capture('reader-desktop-zh-light.png', '/buffett/letters/bh-1987/', { mode: 'zh' });
await capture('reader-desktop-side-dark.png', '/buffett/letters/bh-1987/', { mode: 'side', dark: true });
await capture('reader-mobile-side-light.png', '/buffett/letters/bh-1987/', { width: 390, height: 844, mode: 'side' });
await capture('reader-mobile-zh-dark.png', '/buffett/letters/bh-1987/', { width: 390, height: 844, mode: 'zh', dark: true });
await capture('reader-hash-highlight.png', '/buffett/letters/bh-1987/', { mode: 'side', hash: '#bh-1987-p010' });

await browser.close();
