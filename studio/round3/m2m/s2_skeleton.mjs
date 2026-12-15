export default async (page, ctx) => {
  await page.select('#skeleton-selection', 'human');
  await ctx.sleep(1500);
  const hs = await page.$('#hand-skeleton-selection');
  if (hs && await hs.isVisible()) { await page.select('#hand-skeleton-selection', ctx.args[0] || 'single-bone'); await ctx.sleep(800); }
  await ctx.shot('D:/video-studio-out/round3/m2m/02_skeleton_choice.png');
  await page.click('#load-skeleton-button');
  await ctx.sleep(3000);
  await ctx.shot('D:/video-studio-out/round3/m2m/03_edit_skeleton.png');
  console.log(await page.evaluate(() => document.querySelector('#tool-panel').innerText.slice(0, 1500)));
};
