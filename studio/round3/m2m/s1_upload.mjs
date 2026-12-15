export default async (page, ctx) => {
  const file = ctx.args[0] || 'D:/video-studio-out/round3/models/human.glb';
  const inp = await page.$('#model-upload');
  await inp.uploadFile(file);
  await ctx.sleep(4000);
  await ctx.shot('D:/video-studio-out/round3/m2m/01_uploaded.png');
  const t = await page.evaluate(() => document.querySelector('#tool-panel').innerText.slice(0, 1500));
  console.log(t);
  const opts = await page.evaluate(() => [...document.querySelectorAll('#skeleton-selection option, #hand-skeleton-selection option')].map(o => o.value + '=' + o.textContent));
  console.log(opts.join(' | '));
};
