const { open, klaar, foto } = require('./plaatjes.js');
const POORT = 8613;
(async () => {
  const { page, browser } = await open('tijden', { poort: POORT, hoog: 1500 });
  const hoofd = page.locator('[data-testid=stMainBlockContainer]');
  await foto(page, 'tijdsanalyse-1', { stuk: hoofd, maxHoog: 1150, nummers: [
    [page.locator('[class*=st-key-tk_]').first(), '1'], [page.locator('[class*=st-key-tijd_bemet]'), '2'],
    [page.locator('[class*=st-key-ks_kaart_tijd_filters]'), '3'], [page.locator('[class*=st-key-tk_][class*=_a0]'), '4'],
    [page.locator('[data-testid=stExpander]').filter({ hasText: 'Meer artikelen' }), '5']] });
  const rood = page.locator('[class*=st-key-tijd_bemet]').first();
  await rood.locator('summary').click(); await klaar(page);
  console.log(await rood.innerText());
  await foto(page, 'tijdsanalyse-2', { stuk: rood });
  await rood.getByRole('button', { name: 'Openen' }).first().click(); await klaar(page);
  const dlg = page.getByRole('dialog');
  console.log(await dlg.innerText());
  const oud = dlg.getByText(/Oudere registraties/);
  if (await oud.count()) { await oud.click(); await klaar(page); }
  await dlg.screenshot({ path: 'plaatjes/tijdsanalyse-3.jpg', type: 'jpeg', quality: 80 });
  await page.keyboard.press('Escape'); await klaar(page);
  await rood.locator('summary').click(); await klaar(page);
  await page.getByText('Filters', { exact: true }).click(); await klaar(page);
  await foto(page, 'tijdsanalyse-4', { stuk: page.locator('[class*=st-key-ks_kaart_tijd_filters]') });
  await browser.close();
})();
