const PICK = ['idle-subtle', 'pickup-table', 'interact', 'head-nod', 'idle-listening'];
export default async (page, ctx) => {
  const play = ctx.args[0] || 'pickup-table';
  await page.click(`button[data-action=play-animation][data-animation-id="assets/human/animations/${play}.glb"]`);
  await ctx.sleep(Number(ctx.args[1] || 1600));
  await ctx.shot(`D:/video-studio-out/round3/m2m/05_play_${play}.png`);
  for (const id of PICK) {
    const sel = `#animations-items input[value="assets/human/animations/${id}.glb"]`;
    const on = await page.$eval(sel, (e) => e.checked);
    if (!on) await page.$eval(sel, (e) => e.click());
  }
  await ctx.sleep(500);
  console.log(await page.evaluate(() => document.querySelector('#download-control-mount').innerText));
  console.log(await page.evaluate(() => document.querySelector('#download-control-mount').innerHTML.slice(0, 2500)));
};
