// Plaatjes voor de werkinstructie Voorraadbeheer (poort 8615).
const path = require('path');
const { open, klaar, foto } = require(path.join(__dirname, 'plaatjes.js'));

(async () => {
  const { page, browser } = await open('voorraad', { poort: 8615, breed: 1280, hoog: 1200 });
  const tegel = (n) => page.locator('[class*="st-key-ks_klik_vr_"]').nth(n);
  await foto(page, 'voorraad-1', { nummers: [[page.getByText('Laatst bijgewerkt'), '1'],
    [page.locator('.st-key-ks_kaart_voorraad_zoek [data-testid=stColumn]').nth(0), '2'],
    [page.locator('.st-key-ks_kaart_voorraad_zoek [data-testid=stColumn]').nth(1), '3'],
    [page.locator('.st-key-ks_kaart_voorraad_zoek [data-testid=stColumn]').nth(2), '4'],
    [page.getByText('artikelen', { exact: false }).filter({ hasText: ' van ' }), '5'], [tegel(0), '6']] });
  await foto(page, 'voorraad-2', { stuk: tegel(1) });
  const hoofd = page.locator('[data-testid=stMain] [data-testid=stMainBlockContainer]');
  await page.getByPlaceholder('Zoek op artikelnummer').fill('huis');
  await page.waitForTimeout(1200); await klaar(page);
  await foto(page, 'voorraad-3', { stuk: hoofd, maxHoog: 850 });
  await page.getByPlaceholder('Zoek op artikelnummer').fill('');
  await page.waitForTimeout(1200); await klaar(page);
  const kies = async (nr, tekst) => {
    await page.locator('.st-key-ks_kaart_voorraad_zoek [data-testid=stSelectbox]').nth(nr).click();
    await page.getByRole('option', { name: tekst, exact: true }).click(); await klaar(page);
  };
  await kies(0, 'Uitbesteed (alles)');
  await foto(page, 'voorraad-4', { stuk: hoofd, maxHoog: 900 });
  await kies(0, 'Voorraad onder minimum');
  await foto(page, 'voorraad-5', { stuk: hoofd, maxHoog: 900 });
  await kies(0, 'Alle artikelen');
  await kies(1, 'Tekort maar al gepland');
  await foto(page, 'voorraad-6', { stuk: hoofd, maxHoog: 900 });
  await kies(1, 'Geen testfilter');
  await page.setViewportSize({ width: 1280, height: 2400 });
  await tegel(0).getByRole('button').click({ force: true }); await klaar(page);
  const v = page.getByRole('dialog'); await page.waitForTimeout(1500);
  await foto(page, 'voorraad-7', { stuk: v, maxHoog: 1215 });
  await browser.close();
})();
