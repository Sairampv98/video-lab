// Turn on the weight painting step, mirror on, preview the weights, then finish the skeleton (bind).
const O = 'D:/video-studio-out/round3/m2m-hand';
export default async (page, ctx) => {
  const cb = await page.$('#enable-weight-paint-step');
  if (cb && !(await cb.evaluate((e) => e.checked))) await cb.evaluate((e) => e.click());
  const pp = await page.$('#preview-painted'); if (pp) { await pp.click().catch(() => {}); await ctx.sleep(800); }
  await ctx.sleep(500);
  await ctx.shot(`${O}/04_weights_preview.png`);
  await page.click('#action_bind_pose');
  await ctx.sleep(7000);
  await ctx.shot(`${O}/05_weight_step.png`);
  console.log(await page.evaluate(() => document.querySelector('#tool-panel').innerText.slice(0, 1500)));
  console.log('bones:', await page.evaluate(() => [...document.querySelectorAll('#weight-paint-bone option')].map((o) => o.value).join(' ')));
};
