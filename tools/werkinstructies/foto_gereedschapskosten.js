const { open, klaar, foto } = require('./plaatjes.js');
const POORT = 8613;
(async () => {
  const { page, browser } = await open('gereedschap_kosten', { poort: POORT, breed: 1700, hoog: 1500 });
  const hoofd = page.locator('[data-testid=stMainBlockContainer]');
  const kaart = k => page.locator(`[class*=st-key-ks_kaart_gk_${k}]`).first();
  await foto(page, 'gereedschapskosten-1', { stuk: hoofd, maxHoog: 1150, nummers: [
    [kaart('keuze'), '1'], [page.getByRole('tablist'), '2'], [kaart('totaal'), '3'],
    [page.locator('[data-testid=stAlert], [data-testid=stAlertContainer]'), '4'], [kaart('orders'), '5'],
    [page.locator('[data-testid=stExpander]'), '6'], [kaart('een'), '7']] });
  const v = page.getByRole('combobox', { name: 'Order', exact: true });
  await v.click(); await v.fill('80001'); await page.waitForTimeout(600);
  await page.getByRole('option', { name: '80001/001' }).click(); await klaar(page);
  await foto(page, 'gereedschapskosten-2', { stuk: kaart('een') });
  await page.getByRole('tab', { name: /Per artikel/ }).click(); await klaar(page);
  await foto(page, 'gereedschapskosten-3', { stuk: kaart('indeling') });
  await page.getByRole('radio', { name: 'Machinegroep' }).check({ force: true }); await klaar(page);
  await foto(page, 'gereedschapskosten-4', { stuk: kaart('indeling') });
  await browser.close();
})();
