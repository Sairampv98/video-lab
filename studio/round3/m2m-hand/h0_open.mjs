// Hand guide, part 1 (round 3, part H): the create page, a model with fingers (the CC0 base body), the Human rig with
// all fingers, edit skeleton, weight painting step, bind, a test clip, export. Screens: D:/video-studio-out/round3/m2m-hand/
const O = 'D:/video-studio-out/round3/m2m-hand';
export default async (page, ctx) => {
  await page.goto('http://127.0.0.1:8771/create.html', { waitUntil: 'networkidle2', timeout: 60000 });
  await ctx.sleep(2500);
  await ctx.shot(`${O}/00_create.png`);
  const file = ctx.args[0] || 'D:/video-studio-out/round3/src/mesh2motion/app/static/assets/human/variations/base.glb';
  await (await page.$('#model-upload')).uploadFile(file);
  await ctx.sleep(4500);
  await ctx.shot(`${O}/01_uploaded.png`);
  await page.select('#skeleton-selection', 'human');
  await ctx.sleep(1500);
  await page.select('#hand-skeleton-selection', 'all-fingers');
  await ctx.sleep(800);
  await ctx.shot(`${O}/02_skeleton_choice.png`);
  await page.click('#load-skeleton-button');
  await ctx.sleep(3500);
  await ctx.shot(`${O}/03_edit_skeleton.png`);
  console.log(await page.evaluate(() => document.querySelector('#tool-panel').innerText.slice(0, 900)));
};
