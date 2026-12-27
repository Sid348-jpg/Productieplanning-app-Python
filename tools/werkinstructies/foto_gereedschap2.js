const { open, klaar, foto } = require('./plaatjes.js');
const POORT = 8613;
(async () => {
  const { page, browser } = await open('gereedschap', { poort: POORT, hoog: 1600 });
  await page.getByRole('tab', { name: 'Overzicht' }).click(); await klaar(page);
  await page.locator('[class*=st-key-ks_kaart_gt_bm_9001] button').nth(1).click(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 3600 }); await klaar(page);
  const dlg = page.getByRole('dialog');
  await dlg.getByRole('button', { name: /PDF-rapport maken/ }).click(); await klaar(page);
  await dlg.getByText('Wijzigen of verwijderen').click(); await klaar(page);
  const b = await dlg.boundingBox();
  const kop = await dlg.getByText('Rapport naar de leverancier').boundingBox();
  const uit = await dlg.locator('[data-testid=stExpander]').boundingBox();
  await page.screenshot({ path: 'plaatjes/gereedschap-8.jpg', type: 'jpeg', quality: 78,
    clip: { x: b.x, y: kop.y - 20, width: b.width, height: uit.y - kop.y + 230 } });
  const onder = await dlg.getByRole('button', { name: 'Test verwijderen' }).boundingBox();
  await page.screenshot({ path: __dirname + '/uit/g_wijzig.png', clip: { x: b.x, y: uit.y, width: b.width, height: onder.y - uit.y + 60 } });
  await page.keyboard.press('Escape'); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 1600 }); await klaar(page);
  await page.getByRole('tab', { name: 'Grafiek' }).click(); await klaar(page);
  const hoofd = page.locator('[data-testid=stMainBlockContainer]');
  const t1 = await page.getByRole('tab', { name: 'Grafiek' }).boundingBox();
  const h = await hoofd.boundingBox();
  const k = await page.locator('[class*=st-key-ks_kaart_gt_grafiek_2]').boundingBox();
  await page.screenshot({ path: 'plaatjes/gereedschap-9.jpg', type: 'jpeg', quality: 78,
    clip: { x: h.x + 40, y: t1.y - 20, width: h.width - 80, height: k.y + k.height - t1.y + 40 } });
  await page.getByRole('tab', { name: 'Instelblad' }).click(); await klaar(page);
  const v = page.getByRole('combobox', { name: 'Artikel' }).first();
  await v.click(); await v.press('ArrowDown'); await page.waitForTimeout(600);
  await page.getByRole('option', { name: /F\.1001\.10/ }).first().click(); await klaar(page);
  await page.getByText('Kopiëren naar ander artikel').first().click(); await klaar(page);
  const t2 = await page.getByRole('tab', { name: 'Instelblad' }).boundingBox();
  const k2 = await page.locator('[class*=st-key-ks_kaart_gt_instel_]').first().boundingBox();
  await page.screenshot({ path: 'plaatjes/gereedschap-10.jpg', type: 'jpeg', quality: 78,
    clip: { x: h.x + 40, y: t2.y - 20, width: h.width - 80, height: Math.min(1600 - t2.y + 20, k2.y + k2.height - t2.y + 40) } });
  await browser.close();
})();
