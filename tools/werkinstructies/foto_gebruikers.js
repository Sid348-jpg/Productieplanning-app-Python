const { open, klaar, foto } = require('./plaatjes.js');
const ruim = (l) => ({ first: () => ({ boundingBox: async () => { const b = await l.first().boundingBox(); return b && { x: b.x - 10, y: b.y - 3, width: b.width + 14, height: b.height + 6 }; } }) });
(async () => {
  const { page, browser } = await open('gebruikers', { poort: 8616, hoog: 1500 });
  const main = page.locator('[data-testid=stMain]');
  const veld = (t) => main.locator('[data-testid=stElementContainer]').filter({ hasText: t });
  const blok = main.locator('[data-testid=stMainBlockContainer]');
  const vink = (t) => main.locator('[data-testid=stCheckbox]').filter({ hasText: t });
  await foto(page, 'gebruikers-1', { nummers: [
    [ruim(vink('Het account bestaat al')), '1'], [ruim(main.locator('[data-testid=stTextInput]').nth(0)), '2'],
    [ruim(main.locator('[data-testid=stTextInput]').nth(1)), '3'], [ruim(main.locator('[data-testid=stMultiSelect]').first()), '4'],
    [ruim(vink('Mag orders stoppen').first()), '5'], [ruim(main.getByRole('button', { name: 'Gebruiker opslaan' })), '6'],
    [ruim(main.locator('[data-testid=stExpander]').first()), '7']], maxHoog: 1500 });
  await main.getByLabel('E-mail').fill('jan.voorbeeld@voorbeeld.nl'); await page.keyboard.press('Tab'); await klaar(page);
  await main.getByLabel('Wachtwoord (minimaal 8 tekens)').fill('voorbeeld123'); await page.keyboard.press('Tab'); await klaar(page);
  const kies = main.locator('[data-testid=stMultiSelect]').first();
  for (const n of ['Overzicht › Dashboard', 'Verspaning › Productieplanning', 'Verspaning › Productieorders']) {
    await kies.locator('input').click(); await kies.locator('input').fill(n); await page.waitForTimeout(500);
    await page.keyboard.press('Enter'); await klaar(page); await page.keyboard.press('Escape');
  }
  await vink('Mag orders stoppen').first().locator('label').click(); await klaar(page);
  await vink('Mag materiaal plaatsen').first().locator('label').click(); await klaar(page);
  const boven = await main.getByRole('heading', { name: 'Nieuwe gebruiker' }).boundingBox();
  const knop = await main.getByRole('button', { name: 'Gebruiker opslaan' }).boundingBox();
  await page.screenshot({ path: 'plaatjes/gebruikers-2.jpg', type: 'jpeg', quality: 78, clip: { x: boven.x - 10, y: boven.y - 8, width: 1265 - boven.x, height: knop.y + knop.height - boven.y + 20 } });
  await main.getByLabel('Wachtwoord (minimaal 8 tekens)').fill(''); await main.getByLabel('Wachtwoord (minimaal 8 tekens)').pressSequentially('voorbeeld123'); await page.keyboard.press('Enter'); await klaar(page);
  await main.getByRole('button', { name: 'Gebruiker opslaan' }).click(); await klaar(page);
  const exp = main.locator('[data-testid=stExpander]').filter({ hasText: 'jan.voorbeeld' });
  await exp.locator('summary').click(); await page.waitForTimeout(1500);
  await page.setViewportSize({ width: 1280, height: 1500 }); await page.waitForTimeout(800);
  await foto(page, 'gebruikers-3', { stuk: exp, maxHoog: 900, nummers: [[ruim(exp.getByRole('button', { name: 'Opslaan' })), '1'], [ruim(exp.getByRole('button', { name: 'Toegang intrekken' })), '2']] });
  const m = await main.locator('[data-testid=stAlert]').first().boundingBox();
  await page.evaluate(() => window.scrollTo(0, 0));
  console.log(await main.innerText());
  await exp.getByRole('button', { name: 'Toegang intrekken' }).click(); await klaar(page);
  const a = main.locator('[data-testid=stAlert]').first();
  await foto(page, 'gebruikers-4', { stuk: a });
  await browser.close();
})();
