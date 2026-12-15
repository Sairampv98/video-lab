// Composer (Remix) and Retarget pages: screenshots + visible text for the guide
export default async (page, ctx) => {
  for (const [name, url] of [['composer', 'composer/index.html'], ['retarget', 'retarget/index.html']]) {
    await page.goto('http://127.0.0.1:8771/' + url, { waitUntil: 'networkidle2', timeout: 60000 }).catch((e) => console.log('nav', e.message));
    await ctx.sleep(5000);
    await ctx.shot(`D:/video-studio-out/round3/m2m-h/10_${name}.png`);
    console.log(name.toUpperCase(), (await page.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ').slice(0, 900));
  }
};
