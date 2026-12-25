// For tests/test_start_desk.py: opens the address start-video-lab.sh printed in headless Chrome and prints one JSON line
// starting with "DESK ": the page it opens on, the first entry of its list, and the title after "New video" makes a project.
//   node tests/desk_start_page.mjs DESK_URL TITLE
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, title] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  await page.waitForSelector('#main h2', { timeout: 120000 });
  out.opens_on = await page.$eval('#main h2', (e) => e.textContent.trim());
  out.first = await page.$eval('#nav button', (e) => e.textContent.trim());
  out.on = await page.$eval('#nav button.on', (e) => e.textContent.trim());
  await page.click('#nav button');
  await page.waitForSelector('#newtitle');
  await page.type('#newtitle', title);
  await Promise.all([page.waitForNavigation({ timeout: 300000 }), page.click('#newgo')]);
  await page.waitForSelector('#title', { timeout: 60000 });
  await page.waitForFunction(() => document.querySelector('#title').textContent.startsWith('Review: '), { timeout: 60000 });
  out.title_after = await page.$eval('#title', (e) => e.textContent);
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
