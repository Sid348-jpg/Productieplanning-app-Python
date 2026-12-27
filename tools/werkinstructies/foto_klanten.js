// Plaatjes voor de werkinstructie Klanten (poort 8615, demo vers gestart; klantenapp op 8625).
const path = require('path');
const { open, klaar, foto } = require(path.join(__dirname, 'plaatjes.js'));

(async () => {
  const { page, browser } = await open('klanten', { poort: 8615, breed: 1280, hoog: 2180 });
  const blok = page.locator('[data-testid=stMainBlockContainer]');
  const kop = (t) => page.getByRole('heading', { name: t });
  await foto(page, 'klanten-1', { nummers: [[kop('Leverdatums goedkeuren'), '1'], [kop('Mijn contactgegevens'), '2'],
    [kop('Klant uitnodigen'), '3'], [kop('Uitgenodigde klanten'), '4'], [page.getByText('Meldingen instellen'), '5']] });
  const kaart = (t) => page.locator('[data-testid=stVerticalBlockBorderWrapper], [data-testid=stVerticalBlock]')
    .filter({ hasText: t }).filter({ has: page.getByRole('button', { name: 'Goedkeuren' }) }).last();
  await foto(page, 'klanten-2', { stuk: kaart('order 91005/001') });
  await foto(page, 'klanten-3', { stuk: page.locator('[data-testid=stForm]').first() });
  await page.getByRole('combobox', { name: /Klant \(naam uit Bemet\)/ }).click();
  await page.getByRole('option', { name: 'Tuinbouwtechniek Voorbeeld BV' }).click(); await klaar(page);
  await page.getByLabel('E-mailadres van de klant').fill('info@tuinbouwtechniek.voorbeeld');
  await page.getByLabel('E-mailadres van de klant').press('Tab');
  await foto(page, 'klanten-4', { stuk: page.locator('[data-testid=stForm]').nth(1) });
  await page.getByRole('button', { name: 'Uitnodigen', exact: true }).click(); await klaar(page);
  await foto(page, 'klanten-5', { stuk: page.locator('[data-testid=stVerticalBlock]').filter({ has: page.locator('.st-key-kl_verberg') }).last() });
  await page.getByRole('button', { name: /Doorgegeven/ }).click(); await klaar(page);
  await page.locator('.st-key-kl_weg_k2 button').click(); await klaar(page);
  // Alleen de lijst met uitgenodigde klanten
  const boven = await kop('Uitgenodigde klanten').boundingBox();
  const onder = await page.getByText('Wachtwoord kwijt?').boundingBox();
  const vak = await blok.boundingBox();
  await page.screenshot({ path: path.join(__dirname, 'plaatjes', 'klanten-6.jpg'), type: 'jpeg', quality: 78,
    clip: { x: vak.x + 60, y: boven.y - 14, width: vak.width - 120, height: onder.y + onder.height - boven.y + 28 } });
  await page.goto('http://localhost:8615/klanten'); await klaar(page);
  await page.locator('[class*=st-key-kl_goed_91005] button').click(); await klaar(page);
  await foto(page, 'klanten-7', { stuk: blok, maxHoog: 620 });
  await browser.close();
})();
