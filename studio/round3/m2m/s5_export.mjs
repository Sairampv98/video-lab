export default async (page, ctx) => {
  // show the selected list for the guide picture
  await page.click('#animation-view-selected').catch(() => {});
  await ctx.sleep(800);
  await page.click('#download-settings-toggle');
  await ctx.sleep(600);
  await ctx.shot('D:/video-studio-out/round3/m2m/06_selected_download.png');
  await page.click('#download-settings-toggle');
  await ctx.sleep(300);
  await page.click('#export-button');
  await ctx.sleep(8000);
  await ctx.shot('D:/video-studio-out/round3/m2m/07_after_export.png');
  console.log(await page.evaluate(() => document.body.innerText.slice(0, 600)));
};
