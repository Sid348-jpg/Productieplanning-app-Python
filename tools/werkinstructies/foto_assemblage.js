// Plaatjes voor de werkinstructie Assemblageplanning (poort 8615, demo vers gestart).
const path = require('path');
const { open, klaar, foto } = require(path.join(__dirname, 'plaatjes.js'));

(async () => {
  const { page, browser } = await open('assemblage', { poort: 8615, breed: 1400, hoog: 1100 });
  const hoofd = page.locator('[data-testid=stMain]');
  const tab = (n) => page.getByRole('tab', { name: n });
  const paneel = () => page.locator('[role=tabpanel]:visible').first();
  const tabel = () => paneel().locator('.vak');
  await foto(page, 'assemblage-1', { nummers: [
    [page.getByText('Laatst bijgewerkt'), '1'], [page.getByLabel('Zoeken'), '2'], [page.locator('[role=tablist]'), '3'],
    [page.getByText('Meldingen instellen'), '4'], [paneel().getByRole('button', { name: 'Print op A3' }), '5'],
    [tabel(), '6']] });
  await page.setViewportSize({ width: 1750, height: 1100 });
  await page.locator('[data-testid=stSidebarCollapseButton] button').click({ force: true }); await klaar(page);
  await foto(page, 'assemblage-2', { stuk: tabel(), nummers: [[tabel().locator('th.vink').first(), '1'],
    [tabel().locator('td', { hasText: '🔔' }).locator('.artikel'), '2'], [tabel().locator('th', { hasText: 'wk 49' }), '3'],
    [tabel().locator('tr.totaal td', { hasText: 'Totaal' }).first(), '4']] });
  await tabel().locator('td', { hasText: '🔔' }).locator('.artikel').click();
  await klaar(page);
  const venster = page.getByRole('dialog');
  await venster.getByText('Meldingen instellen').click();
  await page.waitForTimeout(800);
  await foto(page, 'assemblage-3', { stuk: venster, nummers: [[venster.getByText('Volg deze order'), '1'], [venster.getByText('Meldingen instellen'), '2']] });
  await page.keyboard.press('Escape');
  await klaar(page);
  await tab('Planning THG').click(); await klaar(page);
  await foto(page, 'assemblage-4', { stuk: hoofd.locator('[data-testid=stTabs]') });
  await tab('Overzicht GW').click(); await klaar(page);
  await foto(page, 'assemblage-5', { stuk: hoofd.locator('[data-testid=stTabs]'), maxHoog: 1000 });
  await tab('Gereed GW').click(); await klaar(page);
  await foto(page, 'assemblage-6', { stuk: hoofd.locator('[data-testid=stTabs]') });
  await tab('Planning GW').click(); await klaar(page);
  await page.getByLabel('Zoeken').fill('Kassenbouw');
  await page.getByLabel('Zoeken').press('Enter'); await klaar(page);
  await foto(page, 'assemblage-7', { stuk: hoofd.locator('[data-testid=stVerticalBlock]').first(), maxHoog: 700 });
  await page.goto('http://localhost:8615/beheer'); await klaar(page);
  await page.getByRole('tab', { name: 'Importeren' }).click().catch(() => {}); await klaar(page);
  const kaart = page.locator('.st-key-ks_kaart_bh_assemblage');
  await foto(page, 'assemblage-8', { stuk: kaart });
  await browser.close();
})();
