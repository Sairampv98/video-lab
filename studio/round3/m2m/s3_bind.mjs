export default async (page, ctx) => {
  // weights preview first (shows how the auto skinning spreads)
  const btns = await page.$$('#mesh-preview-group button, #mesh-preview-group label, #preview-painted');
  const pp = await page.$('#preview-painted'); if (pp) { await pp.click().catch(() => {}); await ctx.sleep(800); }
  await page.click('#action_bind_pose');
  await ctx.sleep(6000);
  await ctx.shot('D:/video-studio-out/round3/m2m/04_bound.png');
  console.log(await page.evaluate(() => document.querySelector('#tool-panel').innerText.slice(0, 1200)));
  const n = await page.evaluate(() => document.querySelectorAll('#animations-items input[type=checkbox]').length);
  console.log('animation checkboxes', n);
  const names = await page.evaluate(() => [...document.querySelectorAll('#animations-items .anim-item, #animations-items label, #animations-items li')].slice(0, 12).map(e => e.innerText.trim().replace(/\s+/g, ' ')));
  console.log(names.join(' | '));
  console.log(await page.evaluate(() => document.querySelector('#animations-items').innerHTML.slice(0, 1500)));
};
