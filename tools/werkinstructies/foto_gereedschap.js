const { open, klaar, foto } = require('./plaatjes.js');
const POORT = 8613;
(async () => {
  const { page, browser } = await open('gereedschap', { poort: POORT, hoog: 2900 });
  const kaart = k => page.locator(`[class*=st-key-ks_kaart_gt_${k}]`).first();
  const kies = async (label, tekst) => {
    const v = page.getByRole('combobox', { name: label }).first();
    await v.click(); await page.waitForTimeout(300);
    await page.getByRole('option', { name: tekst }).first().click(); await klaar(page);
  };
  const vul = async (label, waarde) => {
    const v = page.getByLabel(label, { exact: true }).first();
    await v.fill(String(waarde)); await v.press('Tab'); await klaar(page);
  };
  await foto(page, 'gereedschap-1', { stuk: page.locator('[data-testid=stMainBlockContainer]'), maxHoog: 1100, nummers: [
    [page.locator('[data-baseweb=tab-list], [role=tablist]').first(), '1'],
    [page.getByRole('textbox', { name: 'Code of barcode zoeken in de catalogus' }), '2'],
    [page.locator('[data-testid=stExpander]').first(), '3'],
    [kaart('1'), '4']] });
  const zoek = page.getByRole('textbox', { name: 'Code of barcode zoeken in de catalogus' });
  await zoek.fill('WNMG 080408-DS'); await zoek.press('Enter'); await klaar(page);
  await kies('Soort bewerking', 'Voordraaien');
  await kies('Artikelnummer (F-artikel)', /F\.1001\.10/);
  await kies('Machine', /Sprint 65-3/);
  await kies('Materiaal', 'C45');
  await vul('Seriegrootte (stuks)', 120);
  await kies('Type gereedschap', 'Wisselplaat');
  await kies('Operator', 'Jan Voorbeeld');
  await vul('Snijsnelheid vc (m/min)', 240);
  await vul('Voeding f (mm/omw)', 0.25);
  await vul('Snedediepte ap (mm)', 2);
  await vul('Werkstukdiameter D (mm)', 40);
  await vul('Snijlengte L (mm)', 120);
  await vul('Standtijd per snijkant', 100);
  await vul('Aantal snijkanten', 4);
  await vul('Gemeten cyclustijd (sec per stuk)', 84);
  const vg = page.getByRole('combobox', { name: 'Vergelijk met benchmark' }).first();
  await vg.click(); await vg.press('ArrowDown'); await page.waitForTimeout(800);
  let opts = await page.getByRole('option').allInnerTexts(); console.log(opts);
  if (!opts.length) { await vg.fill('VB (F.1001'); await page.waitForTimeout(800); opts = await page.getByRole('option').allInnerTexts(); console.log('na typen', opts); }
  await page.getByRole('option').filter({ hasText: 'F.1001.10' }).filter({ hasText: 'Voorbeeld Tools' }).first().click(); await klaar(page);
  await foto(page, 'gereedschap-2', { stuk: kaart('1'), maxHoog: 1300 });
  await foto(page, 'gereedschap-3', { stuk: kaart('2'), maxHoog: 900 });
  await foto(page, 'gereedschap-4', { stuk: kaart('4'), maxHoog: 900 });
  await foto(page, 'gereedschap-5', { stuk: kaart('6'), maxHoog: 900 });
  await page.getByRole('tab', { name: 'Overzicht' }).click(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 1600 }); await klaar(page);
  await foto(page, 'gereedschap-6', { stuk: page.locator('[data-testid=stMainBlockContainer]'), maxHoog: 1150, nummers: [
    [page.locator('[data-testid=stExpander]').filter({ hasText: 'Filters' }), '1'],
    [page.getByRole('button', { name: /Excel downloaden/ }), '2'],
    [page.locator('[class*=st-key-ks_kaart_gt_bm_9001]'), '3']] });
  const tegel = page.locator('[class*=st-key-ks_kaart_gt_bm_9001] button').nth(1);
  await tegel.click(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 3200 }); await klaar(page);
  const dlg = page.getByRole('dialog');
  console.log(await dlg.innerText());
  await dlg.screenshot({ path: __dirname + '/uit/g_dlg.png' });
  await foto(page, 'gereedschap-7', { stuk: dlg, maxHoog: 850, marge: 0, nummers: [
    [dlg.getByText('Dit is ons huidige gereedschap (benchmark)'), '1'],
    [dlg.getByRole('combobox', { name: 'Vergelijk met benchmark' }).locator('xpath=ancestor::div[@data-testid="stSelectbox"]'), '2']] });
  await dlg.getByRole('button', { name: /PDF-rapport maken/ }).click(); await klaar(page);
  await dlg.getByText('Wijzigen of verwijderen').click(); await klaar(page);
  await dlg.screenshot({ path: __dirname + '/uit/g_dlg2.png' });
  await browser.close();
})();
