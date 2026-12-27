const { open, klaar, foto } = require('./plaatjes.js');
const poort = 8614;
(async () => {
  let { page, browser } = await open('onderhoud', { poort, hoog: 1400 });
  const main = page.locator('[data-testid=stMain]');
  console.log(await main.innerText());
  const kaarten = page.locator('[class*="st-key-mc_"]');
  await foto(page, 'wekelijks-onderhoud-1', { stuk: main, maxHoog: 1150, nummers: [
    [page.locator('.st-key-knop_onderhoud_verantwoordelijken, [class*="st-key-knop_"]').first().locator('xpath=ancestor::*[@data-testid="stHorizontalBlock"][1]'), '1'],
    [page.locator('.ks-tegels'), '2'], [page.locator('[class*="st-key-mc_"][class*="Sprint_50"], [class*="st-key-mc_"]').first(), '3']] });
  const groep = page.locator('[class*="st-key-ks_kaart_og_"]').nth(2);
  await page.setViewportSize({ width: 1280, height: 2600 }); await klaar(page);
  await foto(page, 'wekelijks-onderhoud-2', { stuk: groep, maxHoog: 1000 });
  // afvinklijst
  await page.setViewportSize({ width: 1280, height: 3600 }); await klaar(page);
  const vt = kaarten.filter({ hasText: 'P90' }).first();
  await vt.getByRole('button', { name: 'Afvinklijst' }).click(); await klaar(page);
  const d = page.locator('[role=dialog]');
  for (const c of await d.locator('[data-testid=stCheckbox]').all()) { await c.locator('label').click(); await page.waitForTimeout(150); }
  await klaar(page);
  const n = d.locator('[data-testid=stNumberInput] input');
  await n.nth(0).fill('6.5'); await n.nth(0).press('Enter'); await klaar(page);
  await n.nth(1).fill('80'); await n.nth(1).press('Enter'); await klaar(page);
  await d.getByText('Oranje: er moet').click(); await klaar(page);
  const t = d.locator('textarea').last(); await t.fill('Voorbeeld: filter van de olienevelafzuiging is vol.'); await t.blur(); await klaar(page);
  console.log(await d.innerText());
  await foto(page, 'wekelijks-onderhoud-3', { stuk: d, maxHoog: 3600 });
  await d.getByRole('button', { name: 'Opslaan' }).click(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 2600 }); await klaar(page);
  console.log((await main.innerText()).slice(0, 700));
  // aandacht nodig
  const rood = page.locator('[class*="st-key-ks_kaart_aandacht_990"]');
  const kop = page.getByText(/Aandacht nodig/).first();
  await kop.scrollIntoViewIfNeeded();
  await foto(page, 'wekelijks-onderhoud-4', { stuk: rood, maxHoog: 600, nummers: [[rood.locator('[data-testid=stTextInput]'), '1'], [rood.getByRole('button', { name: 'Monteur ingezet' }), '2']] });
  await page.getByRole('button', { name: 'Verantwoordelijken' }).click(); await klaar(page);
  await foto(page, 'wekelijks-onderhoud-5', { stuk: d, maxHoog: 1300 });
  await d.getByRole('button', { name: 'Annuleren' }).click(); await klaar(page);
  await page.getByRole('button', { name: 'Ingevulde controles' }).click(); await klaar(page); await page.waitForTimeout(1500);
  await page.setViewportSize({ width: 1280, height: 760 }); await klaar(page);
  await foto(page, 'wekelijks-onderhoud-6');
  await page.keyboard.press('Escape'); await klaar(page);
  await page.getByRole('button', { name: 'Controle verwijderen' }).click(); await klaar(page);
  await d.locator('input').first().click(); await page.waitForTimeout(400);
  await page.locator('[role=option]').filter({ hasText: 'H50-1' }).first().click(); await klaar(page);
  await foto(page, 'wekelijks-onderhoud-7', { stuk: d, maxHoog: 900 });
  await browser.close();
})();
