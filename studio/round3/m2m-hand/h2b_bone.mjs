// Weight painting step: pick a bone in the visible "Select Bone" list (the colours then show that bone's weights);
// with the argument 'test', the Test tab then plays a clip on the body.
const O = 'D:/video-studio-out/round3/m2m-hand';
export default async (page, ctx) => {
  const bone = ctx.args[0] || 'clavicle_r';
  const r = await page.evaluate((b) => {
    const sels = [...document.querySelectorAll('select')].filter((s) => s.offsetParent && [...s.options].some((o) => o.value === b));
    if (!sels.length) return 'no select';
    sels[0].value = b;
    sels[0].dispatchEvent(new Event('change', { bubbles: true }));
    return 'ok ' + (sels[0].id || sels[0].name);
  }, bone);
  console.log('select', r);
  await ctx.sleep(1200);
  await ctx.shot(`${O}/06_paint_${bone}.png`);
  if (ctx.args[1] === 'test') {
    const buttons = await page.$$('button');
    for (const x of buttons) {
      if ((await x.evaluate((e) => e.innerText.trim())) === 'Test' && await x.isVisible()) { await x.click(); break; }
    }
    await ctx.sleep(2500);
    await ctx.shot(`${O}/07_test_clip.png`);
    console.log(await page.evaluate(() => document.querySelector('#tool-panel')?.innerText.slice(0, 600)));
  }
};
