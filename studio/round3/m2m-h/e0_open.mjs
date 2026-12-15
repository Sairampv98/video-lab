// Explore page: list rigs and human variations (round 3, part H)
export default async (page, ctx) => {
  await page.goto('http://127.0.0.1:8771/index.html', { waitUntil: 'networkidle2', timeout: 60000 });
  await ctx.sleep(3000);
  console.log(await page.evaluate(() => [...document.querySelectorAll('#skeleton-buttons button, #skeleton-buttons [data-skeleton], #skeleton-buttons *')].slice(0, 30).map(e => e.tagName + ':' + (e.id || '') + ':' + (e.dataset?.skeleton || e.dataset?.value || '') + ':' + (e.innerText || '').trim().slice(0, 30)).join(' | ')));
  await ctx.shot('D:/video-studio-out/round3/m2m-h/00_explore.png');
};
