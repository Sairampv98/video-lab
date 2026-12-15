// Explore page: Human rig, variation "base" (Quaternius, CC0), select the clips we use, open the download settings
const PICK = ctx_pick(['idle-subtle', 'idle-listening', 'head-nod']);
function ctx_pick(d) { const a = process.argv.slice(4); return a.length ? a : d; }
export default async (page, ctx) => {
  await page.click('#load-human-model-button');
  await ctx.sleep(6000);
  console.log('variations:', await page.evaluate(() => [...document.querySelectorAll('.variation-card')].map(c => c.dataset.variation + (c.classList.contains('selected') ? '*' : '')).join(' ')));
  await page.click('.variation-card[data-variation="base"]').catch((e) => console.log('no base card', e.message));
  await ctx.sleep(5000);
  await ctx.shot('D:/video-studio-out/round3/m2m-h/01_human_base.png');
  for (const id of PICK) {
    const sel = `#animations-items input[value="assets/human/animations/${id}.glb"]`;
    const ok = await page.$(sel);
    if (!ok) { console.log('missing', id); continue; }
    if (!(await page.$eval(sel, (e) => e.checked))) await page.$eval(sel, (e) => e.click());
  }
  await ctx.sleep(600);
  console.log('download:', await page.evaluate(() => document.querySelector('#download-control-mount').innerText.slice(0, 600)));
  console.log('license:', await page.evaluate(() => (document.querySelector('#variation-section')?.innerText || '').slice(0, 400)));
};
