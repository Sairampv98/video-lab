// Open the weight painting tools on the right shoulder (clavicle_r / upperarm_r), Add brush, and paint one stroke.
const O = 'D:/video-studio-out/round3/m2m-hand';
export default async (page, ctx) => {
  const d = await page.$('#weight-painting-tools'); if (d) await d.evaluate((e) => { e.hidden = false; e.open = true; });
  const bone = ctx.args[0] || 'upperarm_r';
  await page.select('#weight-paint-bone', bone).catch((e) => console.log('no bone', e.message));
  await page.click('#weight-paint-toggle').catch((e) => console.log('no toggle', e.message));
  await ctx.sleep(1200);
  await ctx.shot(`${O}/06_paint_tools.png`);
  console.log(await page.evaluate(() => document.querySelector('#weight-painting-tools')?.innerText.slice(0, 800)));
};
