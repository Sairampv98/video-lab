// Leave painting, go on to the animations, play a clip to test the shoulders, tick the clips, show download options.
const O = 'D:/video-studio-out/round3/m2m-hand';
export default async (page, ctx) => {
  const t = await page.$('#weight-paint-toggle'); if (t && (await t.evaluate((e) => e.getAttribute('aria-pressed') === 'true'))) await t.click();
  const nx = await page.$$('button'); for (const b of nx) { const s = (await b.evaluate((e) => e.innerText.trim())); if (/^(Next|Continue|Finish|Done)/.test(s) && await b.isVisible()) { console.log('click', s); await b.click(); break; } }
  await ctx.sleep(5000);
  const play = ctx.args[0] || 'pickup-table';
  const pb = await page.$(`button[data-action=play-animation][data-animation-id="assets/human/animations/${play}.glb"]`);
  if (pb) { await pb.click(); await ctx.sleep(Number(ctx.args[1] || 1600)); } else console.log('no play button for', play);
  await ctx.shot(`${O}/07_test_clip.png`);
  console.log(await page.evaluate(() => document.querySelector('#tool-panel')?.innerText.slice(0, 800)));
};
