// Plaatjes voor de werkinstructie Machinebenutting (demo als beheerder). Poort: omgevingsvariabele POORT.
const { open, klaar, foto } = require('./plaatjes.js');
const poort = Number(process.env.POORT || 8612);
const ruim = (loc) => ({ first: () => ({ boundingBox: async () => {
  const b = await loc.first().boundingBox();
  return b && { x: b.x - 14, y: b.y, width: b.width + 14, height: b.height };
} }) });

// Hoofddeel van de pagina zonder de lege ruimte bovenaan
const zonderKop = (page) => { const deel = page.locator('[data-testid=stMainBlockContainer]'); return {
  scrollIntoViewIfNeeded: async () => {},
  boundingBox: async () => { const b = await deel.boundingBox(); return { x: b.x, y: b.y + 105, width: b.width, height: b.height - 105 }; },
}; };

(async () => {
  let { page, browser } = await open('benutting', { poort, hoog: 1700 });
  const filters = page.locator('[data-testid=stHorizontalBlock]').filter({ hasText: 'Machinegroep' }).first();
  const totaal = page.locator('.ks-kaart').first();
  await foto(page, 'benutting-1', { stuk: zonderKop(page), marge: 0, maxHoog: 955, nummers: [
    [ruim(filters), '1'], [ruim(page.locator('.bm3-uitleg')), '2'], [ruim(totaal.locator('.bm3-meters')), '3'],
    [ruim(totaal.getByText('Achterstand:').locator('xpath=ancestor::div[1]')), '4']] });

  // Machinekaarten
  const raster = page.locator('.ks-raster.bm').first();
  await foto(page, 'benutting-2', { stuk: raster, marge: 22 });

  // Eerdere week en één machinegroep
  await page.getByRole('combobox', { name: /Week/ }).click();
  await page.getByRole('option', { name: '2026-49', exact: true }).click();
  await klaar(page);
  await page.getByRole('combobox', { name: /Machinegroep/ }).click();
  await page.getByRole('option', { name: 'D - Vertanden', exact: true }).click();
  await klaar(page);
  await foto(page, 'benutting-3', { stuk: zonderKop(page), marge: 0, maxHoog: 895 });
  await browser.close();
})();
