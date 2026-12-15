export default async (page, ctx) => {
  const b = await page.$$('button'); for (const x of b) { const t = await x.evaluate(e => e.innerText.trim()); if (t === 'Close') { await x.click(); break; } }
  await ctx.sleep(500);
};
