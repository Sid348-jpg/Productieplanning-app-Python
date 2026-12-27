const { open, klaar, foto } = require('./plaatjes.js');
const ruim = (l) => ({ first: () => ({ boundingBox: async () => { const b = await l.first().boundingBox(); return b && { x: b.x - 12, y: b.y - 4, width: b.width + 16, height: b.height + 8 }; } }) });
(async () => {
  const { page, browser } = await open('finance_stilstandkosten', { poort: 8616, hoog: 2300 });
  const main = page.locator('[data-testid=stMain]');
  const h = (n) => main.getByRole('heading', { name: n });
  await foto(page, 'stilstandkosten-1', { maxHoog: 1300, stuk: main.locator('[data-testid=stMainBlockContainer]'), nummers: [
    [ruim(main.locator('[data-testid=stSelectbox]').nth(0)), '1'], [ruim(main.locator('[data-testid=stSelectbox]').nth(1)), '2'],
    [ruim(main.locator('[data-testid=stSelectbox]').nth(2)), '3'],
    [ruim(main.locator('[data-testid=stHorizontalBlock]').filter({ has: page.locator('[data-testid=stMetric]') })), '4'],
    [ruim(main.locator('[data-testid=stAlert]')), '5'], [ruim(h('Per maand')), '6']] });
  const a = await h('Per bewerkingsplaats').boundingBox(), b = await h('Per melding').boundingBox();
  const c = await main.locator('[data-testid=stMainBlockContainer]').boundingBox();
  const eind = await main.locator('[data-testid=stDataFrame]').last().boundingBox();
  await page.screenshot({ path: 'plaatjes/stilstandkosten-2.jpg', type: 'jpeg', quality: 78, clip: { x: a.x - 10, y: a.y - 8, width: 1265 - a.x, height: b.y - a.y - 5 } });
  await page.screenshot({ path: 'plaatjes/stilstandkosten-3.jpg', type: 'jpeg', quality: 78, clip: { x: a.x - 10, y: b.y - 8, width: 1265 - a.x, height: eind.y + eind.height - b.y + 18 } });
  console.log(await main.innerText());
  await browser.close();
})();
