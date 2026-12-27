// Plaatjes voor de werkinstructie Productieorders (demo als beheerder). Poort: omgevingsvariabele POORT.
const { open, klaar, foto } = require('./plaatjes.js');
const poort = Number(process.env.POORT || 8612);

// Hoofddeel van de pagina zonder de lege ruimte bovenaan
const zonderKop = (page) => { const deel = page.locator('[data-testid=stMainBlockContainer]'); return {
  scrollIntoViewIfNeeded: async () => {},
  boundingBox: async () => { const b = await deel.boundingBox(); return { x: b.x, y: b.y + 105, width: b.width, height: b.height - 105 }; },
}; };

(async () => {
  let { page, browser } = await open('orders', { poort, hoog: 1700 });
  const html = (tekst) => page.locator('[data-testid=stHtml], .stHtml').filter({ hasText: tekst }).first();
  const ruim = (loc) => ({ first: () => ({ boundingBox: async () => {
    const b = await loc.first().boundingBox();
    return b && { x: b.x - 14, y: b.y, width: b.width + 14, height: b.height };
  } }) });
  const zoekrij = page.locator('[data-testid=stHorizontalBlock]').filter({ hasText: 'Filter' }).first();
  await foto(page, 'orders-1', { stuk: zonderKop(page), marge: 0, maxHoog: 1225, nummers: [
    [ruim(html('Open orders')), '1'], [ruim(page.locator('[data-testid=stMultiSelect]')), '2'], [ruim(zoekrij), '3'],
    [ruim(page.locator('.ks-kaart').first()), '4']] });

  // Een tegel lezen
  const kaart = page.locator('.ks-kaart').nth(1);
  await foto(page, 'orders-2', { stuk: kaart, marge: 8 });

  // Filteren
  await page.getByRole('combobox', { name: /Status/ }).click();
  await page.getByRole('option', { name: /Gestopt/ }).click();
  await klaar(page);
  await foto(page, 'orders-3', { stuk: zonderKop(page), marge: 0, maxHoog: 900, nummers: [
    [ruim(page.locator('[data-testid=stSelectbox]').first()), '1'],
    [ruim(page.locator('[data-testid=stCaptionContainer]').filter({ hasText: 'van 20 orders' })), '2']] });
  await browser.close();

  // Orders volgen
  ({ page, browser } = await open('orders', { poort, hoog: 1300 }));
  const kies = page.locator('[data-testid=stMultiSelect]');
  for (const order of ['90004', '90012']) {
    await kies.locator('input').click();
    await kies.locator('input').fill(order);
    await page.getByRole('option').first().click();
    await klaar(page);
  }
  await page.keyboard.press('Escape');
  await page.getByText('Meldingen instellen').click();
  await page.waitForTimeout(1500);
  const uitleg = page.locator('[data-testid=stExpander]');
  const samen = { scrollIntoViewIfNeeded: async () => { await page.getByText('Orders die ik volg').scrollIntoViewIfNeeded(); }, boundingBox: async () => {
    const a = await kies.boundingBox(), b = await uitleg.boundingBox();
    return { x: a.x, y: a.y, width: a.width, height: b.y + b.height - a.y };
  } };
  await foto(page, 'orders-4', { stuk: samen, marge: 22, nummers: [[ruim(kies), '1'], [ruim(uitleg), '2']] });
  await browser.close();
})();
