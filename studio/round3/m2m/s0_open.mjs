export default async (page, ctx) => {
  await page.goto('http://127.0.0.1:8771/create.html', { waitUntil: 'networkidle2', timeout: 60000 });
  await ctx.sleep(2500);
  await ctx.shot('D:/video-studio-out/round3/m2m/00_create.png');
  const t = await page.evaluate(() => document.querySelector('#tool-panel').innerText.slice(0, 1500));
  console.log(t);
  const opts = await page.evaluate(() => [...document.querySelectorAll('#model-selection option, #skeleton-selection option')].map(o => o.value + '=' + o.textContent));
  console.log(opts.join(' | '));
};
