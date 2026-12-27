const { open, klaar, foto } = require('./plaatjes.js');
const poort = 8614;
(async () => {
  let { page, browser } = await open('pce', { poort, hoog: 1400 });
  const main = page.locator('[data-testid=stMain]');
  const tegels = page.locator('.ks-tegels').first();
  await foto(page, 'pce-1', { stuk: main, maxHoog: 1260, nummers: [
    [page.locator('[data-testid=stTabs] [role=tablist]'), '1'], [page.locator('.st-key-ks_kaart_pce_filters'), '2'],
    [tegels, '3'], [page.getByText('Per machinegroep').locator('xpath=..'), '4']] });
  const week = page.getByText('PCE per week').locator('xpath=..');
  const lijst = page.locator('.st-key-ks_kaart_pce_orders');
  await page.setViewportSize({ width: 1280, height: 2800 });
  await page.getByText('Tijd op parkeerplaatsen').click(); await klaar(page);
  await page.evaluate(() => {
    const kop = [...document.querySelectorAll('.ks-titel')].find(e => e.textContent === 'PCE per week');
    let el = kop.closest('[data-testid=stElementContainer]');
    for (let v = el.previousElementSibling; v; v = v.previousElementSibling) v.style.display = 'none';
  });
  await page.waitForTimeout(800);
  await foto(page, 'pce-2', { stuk: page.locator('[data-testid=stMainBlockContainer]'), maxHoog: 1150, nummers: [[week, '1'],
    [page.locator('[data-testid=stCheckbox]').first(), '2'], [lijst.locator('[data-testid=stSelectbox]'), '3'],
    [lijst.locator('[data-testid=stExpander]').first(), '4']] });
  console.log(await page.locator('[data-testid=stMain] [data-testid=stDataFrame]').count());
  await page.getByText('Tijd op parkeerplaatsen').click(); await klaar(page);
  const exp = lijst.locator('[data-testid=stExpander]').filter({ hasText: '80015' }).first();
  await exp.locator('summary').click(); await klaar(page);
  await exp.getByText('Volledige tijdlijn tonen').click(); await klaar(page);
  console.log(await exp.innerText());
  await foto(page, 'pce-3', { stuk: exp, maxHoog: 1100 });
  await browser.close();
  ({ page, browser } = await open('pce', { poort, hoog: 1100 }));
  await page.getByRole('tab', { name: 'Overgeslagen stappen' }).click(); await klaar(page);
  console.log(await page.locator('[data-testid=stMain]').innerText());
  await foto(page, 'pce-4', { stuk: page.locator('[data-testid=stMain]'), maxHoog: 950 });
  await browser.close();
})();
