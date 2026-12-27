// Plaatjes voor teksten/kengetallen.md. Gebruik: node foto_kengetallen.js [poort]
const { open, klaar, foto } = require('./plaatjes.js');
const poort = Number(process.argv[2] || 8611);

(async () => {
  const { page, browser } = await open('dashboard', { poort, breed: 1600, hoog: 1900 });
  await page.locator('[data-testid=stSidebar]').hover();
  await page.locator('[data-testid=stSidebarCollapseButton] button').click();
  await page.waitForTimeout(1200);
  await page.mouse.move(2, 2);
  const t = n => page.locator(`.st-key-tegel_${n} .dg-tegel`);
  const stil = i => page.locator('.dg-tegel').filter({ hasText: i });
  const namen = ['orders', 'voorraad', 'planning', 'benutting', 'afkeur', 'pce'];
  const nummers = namen.map((n, i) => [t(n), String(i + 1)]);
  nummers.push([stil('Ongeplande stilstand'), '7'], [stil(/Geplande stilstand(?!.)|^Geplande/), '8'],
    [t('gereedschap'), '9'], [t('overgeslagen'), '10'], [t('controle'), '11']);
  const hoofd = page.locator('[data-testid=stMainBlockContainer]');
  await foto(page, 'kengetallen-1', { nummers, stuk: hoofd, marge: 0, maxHoog: 640 });

  const blok = page.locator('.st-key-ks_kaart_pce_route');
  await foto(page, 'kengetallen-2', { stuk: blok, marge: 6, maxHoog: 1500, nummers: [
    [blok.locator('[data-testid=stButtonGroup] [role]'), '1'],
    [blok.getByText('Totale PCE').locator('xpath=ancestor-or-self::div[1]'), '2'],
  ] });

  await blok.getByRole('radio', { name: '3 maanden' }).or(blok.getByRole('button', { name: '3 maanden' })).first().click();
  await klaar(page); await page.mouse.move(2, 2);
  await foto(page, 'kengetallen-3', { stuk: blok, marge: 6, maxHoog: 420 });
  await browser.close();
})();
