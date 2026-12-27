// Plaatjes voor teksten/tv.md. Gebruik: node foto_tv.js [poort]
const { open, klaar, foto } = require('./plaatjes.js');
const poort = Number(process.argv[2] || 8611);

(async () => {
  const { page, browser } = await open('tv', { poort, breed: 1400, hoog: 1500 });
  await page.locator('[data-testid=stSidebar]').hover();
  await page.locator('[data-testid=stSidebarCollapseButton] button').click();
  await page.waitForTimeout(1200);
  await page.mouse.move(2, 2);
  const vak = page.locator('.st-key-tv_vak_plattegrond');
  const k = n => vak.locator(`[data-kies="${n}"]`).first();
  const dlg = page.locator('[role=dialog]');
  const sluit = async () => { await dlg.getByRole('button', { name: 'Close' }).click(); await klaar(page); };
  const kies = async loc => { await loc.click(); await klaar(page); await page.mouse.move(2, 2); };

  await foto(page, 'tv-1', { stuk: page.locator('[data-testid=stMainBlockContainer]'), marge: 0, maxHoog: 1130, nummers: [
    [vak.locator('.zoomknoppen button'), '1'],
    [vak.locator('g[data-kies="machine:Sprint 65-1"]'), '2'],
    [vak.locator('[data-kies="order:Sprint 65-1:0"]'), '3'],
    [vak.locator('g[data-kies="rek:VSA"]'), '4'],
    [page.getByText('Bijgewerkt om'), '5'],
  ] });

  await kies(k('machine:Sprint 65-1'));
  await foto(page, 'tv-2', { stuk: dlg, marge: 0, maxHoog: 1400 });
  await sluit();

  await kies(k('order:Sprint 65-1:0'));
  await foto(page, 'tv-3', { stuk: dlg, marge: 0, maxHoog: 1400 });
  await sluit();

  await kies(k('rek:VSA'));
  await kies(dlg.locator('[data-kies="loc:VSA-04-3"]'));
  await foto(page, 'tv-4', { stuk: dlg, marge: 0, maxHoog: 1500 });
  await browser.close();
})();
