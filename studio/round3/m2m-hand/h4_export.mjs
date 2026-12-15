// Tick the five clips and open the download options (the guide shows them; nothing is exported here).
const O = 'D:/video-studio-out/round3/m2m-hand';
const PICK = ['idle-subtle', 'pickup-table', 'interact', 'head-nod', 'idle-listening'];
export default async (page, ctx) => {
  for (const id of PICK) {
    const sel = `#animations-items input[value="assets/human/animations/${id}.glb"]`;
    if (await page.$(sel) && !(await page.$eval(sel, (e) => e.checked))) await page.$eval(sel, (e) => e.click());
  }
  await page.click('#download-settings-toggle').catch(() => {});
  await ctx.sleep(700);
  await ctx.shot(`${O}/08_download.png`);
};
