// Plaatjes voor teksten/dashboard.md. Gebruik: node foto_dashboard.js [poort]  (demo vers gestart)
const { open, klaar, foto } = require('./plaatjes.js');
const poort = Number(process.argv[2] || 8611);

(async () => {
  const { page, browser } = await open('', { poort, breed: 1400, hoog: 2600 });
  const vak = page.locator('.st-key-plattegrond_vak');
  const k = n => vak.locator(`[data-kies="${n}"]`).first();
  const dlg = page.locator('[role=dialog]');
  const rust = async () => { await page.mouse.move(2, 2); await page.waitForTimeout(400); };
  const sluit = async () => { await dlg.getByRole('button', { name: 'Close' }).click(); await klaar(page); };
  const kies = async (loc) => { await loc.click(); await klaar(page); };
  const inklappen = async () => {
    await page.locator('[data-testid=stSidebar]').hover();
    await page.locator('[data-testid=stSidebarCollapseButton] button').click();
    await page.waitForTimeout(1200);
  };
  await inklappen();
  await rust();

  // 1 overzicht
  await foto(page, 'dashboard-1', { nummers: [
    [page.locator('[data-testid=stTextInputRootElement]'), '1'],
    [page.locator('[data-testid=stMetricValue] div'), '2'],
    [vak.locator('.zoomknoppen'), '3'],
    [vak.locator('.rekvak'), '4'],
    [page.locator('[data-testid=stExpander]'), '5'],
    [page.locator('.st-key-vsp_stelling [data-testid=stButtonGroup] [role]'), '6'],
    [page.locator('.st-key-verspaning_voor'), '7'],
    [page.locator('.st-key-vsp_historie'), '8'],
  ], stuk: page.locator('[data-testid=stMainBlockContainer]'), marge: 0, maxHoog: 2600 });

  // 2 plattegrond met lampen en kaartjes
  const g = n => vak.locator(`g[data-kies="${n}"]`).first();
  await foto(page, 'dashboard-2', { nummers: [
    [g('machine:Sprint 65-1'), '1'], [g('machine:Star SR38-2'), '2'], [g('machine:H50-2'), '3'],
    [g('machine:CTX400'), '4'], [g('machine:Habrama'), '5'],
  ], stuk: vak.locator('.rekvak'), marge: 6 });

  // 3 machinevenster
  await kies(k('machine:Sprint 65-1')); await rust();
  await foto(page, 'dashboard-3', { stuk: dlg, marge: 0, maxHoog: 1400 });
  await sluit();

  // 4 bak plaatsen
  await kies(k('bakken:HALF'));
  await kies(dlg.locator('[data-kies="loc:HALF-05"]'));
  await dlg.getByLabel('PO-nummer').fill('90003/001');
  await dlg.getByLabel('PO-nummer').press('Enter'); await klaar(page); await rust();
  await foto(page, 'dashboard-4', { stuk: dlg, marge: 0, maxHoog: 1700, nummers: [
    [dlg.locator('[data-kies="loc:HALF-05"]'), '1'], [dlg.getByLabel('PO-nummer'), '2'],
    [dlg.locator('[data-testid=stNumberInput]'), '3'], [dlg.getByRole('button', { name: 'Bak opslaan' }), '4'],
  ] });
  await sluit();

  // 5 bundel plaatsen in stelling (smal venster: de getalvelden staan onder elkaar en zijn goed leesbaar)
  {
    const s = await open('', { poort, breed: 620, hoog: 2000 });
    const d = s.page.locator('[role=dialog]');
    await s.page.locator('.st-key-verspaning_voor [data-kies="loc:VSA-02-1"]').click(); await klaar(s.page);
    await d.getByLabel('PO-nummer').fill('90008/001');
    await d.getByLabel('PO-nummer').press('Enter'); await klaar(s.page);
    for (const [naam, w] of [['Soort materiaal', 'C45'], ['Diameter (mm)', '35'], ['Aantal lengtes', '8']]) {
      await d.getByLabel(naam).fill(w); await d.getByLabel(naam).press('Tab'); await klaar(s.page);
    }
    await d.locator('h3').click(); await klaar(s.page); await s.page.mouse.move(2, 2);
    await foto(s.page, 'dashboard-5', { stuk: d, marge: 0, maxHoog: 1900 });
    await s.browser.close();
  }

  // 6 gereed product: naar voorraad
  await kies(k('bakken:GEREED'));
  await kies(dlg.locator('[data-kies="loc:GEREED-1"]'));
  await dlg.locator('[data-testid=stSelectbox]').click();
  await page.locator('[role=option]').first().click(); await klaar(page);
  await dlg.getByText('Ja, gecontroleerd en naar voorraad').click(); await klaar(page); await rust();
  await foto(page, 'dashboard-6', { stuk: dlg, marge: 0, maxHoog: 1700 });
  await sluit();

  // 7 zoeken
  const zoek = page.getByLabel('Zoek materiaal of locatie');
  await zoek.fill('C45'); await zoek.press('Enter'); await klaar(page); await rust();
  await foto(page, 'dashboard-7', { stuk: page.locator('[data-testid=stMainBlockContainer]'), marge: 0, maxHoog: 990 });
  await zoek.fill(''); await zoek.press('Enter'); await klaar(page);

  // 8 wachttijd per order
  await page.locator('.st-key-vsp_historie label').click(); await klaar(page); await rust();
  const tabel = page.locator('[data-testid=stDataFrame]').last();
  await tabel.scrollIntoViewIfNeeded();
  await foto(page, 'dashboard-8', { stuk: tabel, marge: 100 });
  await browser.close();
})();
