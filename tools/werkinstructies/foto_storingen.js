const { open, klaar, foto } = require('./plaatjes.js');
const poort = 8614;
const kaart = (p, tekst) => p.locator('[class*="st-key-kaart_"]').filter({ hasText: tekst }).first();
const dlg = p => p.locator('[role=dialog] [data-testid=stDialog], [role=dialog]').first();
async function kies(page, vak, keuze) {
  await vak.locator('input').click(); await page.waitForTimeout(400);
  await page.locator('[role=option]').filter({ hasText: keuze }).first().click(); await klaar(page);
}
(async () => {
  let { page, browser } = await open('storingen', { poort, hoog: 1400 });
  const main = page.locator('[data-testid=stMain]');
  console.log(await main.innerText());
  await foto(page, 'storingen-1', { stuk: main, maxHoog: 1300, nummers: [
    [page.locator('.ks-tegels'), '1'], [page.getByRole('button', { name: '+ Stilstand of melding' }), '3'],
    [page.locator('.st-key-ks_kaart_st_filters'), '2'], [page.locator('[class*="st-key-kaart_"]').first(), '4']] });
  // melden
  await page.getByRole('button', { name: '+ Stilstand of melding' }).click(); await klaar(page);
  const d = page.locator('[role=dialog]');
  await page.setViewportSize({ width: 1280, height: 2000 });
  await kies(page, d.locator('[data-testid=stSelectbox]').filter({ hasText: 'Bewerkingsplaats' }), 'DR004');
  await kies(page, d.locator('[data-testid=stSelectbox]').filter({ hasText: 'Oorzaak' }), 'Machinestoring');
  await d.locator('textarea').fill('Voorbeeld: klauwplaat klemt niet meer.'); await d.locator('textarea').blur(); await klaar(page);
  await kies(page, d.locator('[data-testid=stSelectbox]').filter({ hasText: 'Gemeld door' }), 'Siddiq');
  await page.evaluate(() => { // geen echte naam in het plaatje
    for (const e of document.querySelectorAll('[role=dialog] [data-testid=stSelectbox] *'))
      if (!e.children.length && e.textContent.includes('Siddiq')) e.textContent = 'Jan Voorbeeld';
    for (const e of document.querySelectorAll('[role=dialog] [data-testid=stSelectbox] input')) if (e.value.includes('Siddiq')) e.value = 'Jan Voorbeeld';
  });
  await foto(page, 'storingen-2', { stuk: d, maxHoog: 1600 });
  await d.getByRole('button', { name: 'Melden' }).click(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 1400 }); await klaar(page);
  console.log((await main.innerText()).slice(0, 700));
  await foto(page, 'storingen-3', { stuk: main, maxHoog: 620, nummers: [[main.locator('[data-testid=stAlert]').first(), '1']] });
  // monteur
  const k = kaart(page, 'FR002');
  await foto(page, 'storingen-4', { stuk: k, maxHoog: 800, nummers: [[k.locator('[data-testid=stCheckbox]'), '1'], [k.getByRole('button', { name: 'Bijwerken' }), '2']] });
  // bijwerken en oplossen
  await k.getByRole('button', { name: 'Bijwerken' }).click(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 2000 });
  await kies(page, d.locator('[data-testid=stSelectbox]').filter({ hasText: 'Status' }), 'Opgelost');
  await d.getByText('Machine draait weer').click(); await klaar(page);
  await foto(page, 'storingen-5', { stuk: d, maxHoog: 1600 });
  await d.getByRole('button', { name: 'Opslaan' }).click(); await klaar(page);
  console.log(await d.innerText());
  await foto(page, 'storingen-6', { stuk: d, maxHoog: 1200 });
  await d.getByRole('button', { name: 'Opslaan' }).click(); await klaar(page);
  console.log((await main.innerText()).slice(0, 500));
  await browser.close();
})();
