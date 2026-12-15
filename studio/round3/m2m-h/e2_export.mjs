// Explore page: export the base human with the selected clips (GLB)
export default async (page, ctx) => {
  await page.click('#download-settings-toggle').catch(() => {});
  await ctx.sleep(600);
  console.log('settings:', await page.evaluate(() => document.querySelector('#download-control-mount').innerText.slice(0, 500).replace(/\n+/g, ' | ')));
  await ctx.shot('D:/video-studio-out/round3/m2m-h/02_download_settings.png');
  await page.click('#download-settings-toggle').catch(() => {});
  await ctx.sleep(300);
  await page.click('#export-button');
  await ctx.sleep(9000);
  await ctx.shot('D:/video-studio-out/round3/m2m-h/03_after_export.png');
};
