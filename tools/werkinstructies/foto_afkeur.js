const { open, klaar, foto } = require('./plaatjes.js');
const poort = 8614;
const hoofd = p => p.locator('[data-testid=stMain]');
(async () => {
  // Non-conformiteiten
  let { page, browser } = await open('afkeur', { poort, hoog: 1300 });
  const filters = page.locator('.st-key-ks_kaart_afk_filters');
  await foto(page, 'non-conformiteiten-1', { stuk: hoofd(page), maxHoog: 1000, nummers: [
    [filters.locator('[data-testid=stRadio]'), '1'], [filters.locator('[data-testid=stSelectbox]').nth(0), '2'],
    [filters.locator('[data-testid=stSelectbox]').nth(1), '3'], [page.locator('.ks-tegels'), '4'],
    [page.locator('.st-key-ks_kaart_afk_artikelen [data-testid=stExpander]').first(), '5']] });
  const exp = page.locator('.st-key-ks_kaart_afk_artikelen [data-testid=stExpander]');
  console.log((await exp.allInnerTexts()).slice(0, 5).join('\n'));
  console.log(await page.locator('.ks-tegels').innerText());
  await exp.first().locator('summary').click(); await klaar(page);
  console.log((await exp.first().innerText()).slice(0, 900));
  await foto(page, 'non-conformiteiten-2', { stuk: exp.first(), maxHoog: 800 });
  const knop = exp.first().locator('button').first();
  if (await knop.count()) { await knop.click(); await klaar(page);
    await page.setViewportSize({ width: 1280, height: 420 }); await klaar(page); await foto(page, 'non-conformiteiten-3'); await page.keyboard.press('Escape'); }
  await browser.close();
  ({ page, browser } = await open('afkeur', { poort, hoog: 1100 }));
  await page.getByText('App en Excel samen').click(); await klaar(page);
  await foto(page, 'non-conformiteiten-4', { stuk: hoofd(page), maxHoog: 600, nummers: [[page.locator('.st-key-ks_kaart_afk_filters [data-testid=stRadio]'), '1']] });
  console.log(await page.locator('.st-key-ks_kaart_afk_filters').innerText(), await page.locator('.ks-tegels').innerText());
  await browser.close();
})();
