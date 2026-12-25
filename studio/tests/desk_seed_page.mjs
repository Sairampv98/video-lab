// For tests/test_story_seeds.py: opens the desk's New video page in headless Chrome, reads the story outlines its form offers,
// picks one and makes the video. Prints one JSON line starting with "DESK ".
//   node tests/desk_seed_page.mjs DESK_URL SEED
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, seed] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  await page.click('#nav button');                                   // New video, the first entry
  await page.waitForFunction(() => document.querySelectorAll('#newseed option').length > 1, { timeout: 60000 });
  out.options = await page.$$eval('#newseed option', (os) => os.map((o) => [o.value, o.textContent]));
  await page.select('#newseed', seed);
  out.title = await page.$eval('#newtitle', (e) => e.value);
  out.hook = await page.$eval('#newhook', (e) => e.textContent);
  await Promise.all([page.waitForNavigation({ timeout: 300000 }), page.click('#newgo')]);
  await page.waitForFunction(() => document.querySelector('#title').textContent.startsWith('Review: '), { timeout: 60000 });
  out.title_after = await page.$eval('#title', (e) => e.textContent);
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
