// Plaatjes voor teksten/inloggen.md.
// Gebruik: node foto_inloggen.js [poort]            (demo als beheerder): plaatjes 1, 5, 6, 7, 8
//          node foto_inloggen.js [poort] collega    (demo als operator@voorbeeld.nl): plaatje 3
//          node foto_inloggen.js [poort] geen       (demo als geen@voorbeeld.nl): plaatje 4
const { open, klaar, foto } = require('./plaatjes.js');
const poort = Number(process.argv[2] || 8611);
const wie = process.argv[3] || 'beheerder';

(async () => {
  if (wie !== 'beheerder') {
    const { page, browser } = await open('', { poort, breed: 1280, hoog: 800 });
    const balk = page.locator('[data-testid=stSidebar]');
    await foto(page, wie === 'geen' ? 'inloggen-4' : 'inloggen-3', wie === 'geen' ? {} : {
      stuk: balk, marge: 0, maxHoog: 720, nummers: [
        [balk.locator('[data-testid=stSidebarNavLink][aria-current=page]'), '1'],
        [balk.getByText('Ingelogd als'), '2'],
        [balk.getByRole('button', { name: 'Uitloggen' }), '3'],
      ] });
    await browser.close();
    return;
  }

  let { page, browser } = await open('', { poort, inloggen: false, breed: 1400, hoog: 900 });
  await foto(page, 'inloggen-1', { stuk: page.locator('.st-key-inlog'), marge: 30 });
  await browser.close();

  ({ page, browser } = await open('', { poort, telefoon: true }));
  const knop = page.locator('[data-testid=stExpandSidebarButton], [data-testid=stSidebarCollapsedControl] button').first();
  await foto(page, 'inloggen-5', {});
  await knop.click(); await page.waitForTimeout(1500);
  await foto(page, 'inloggen-6');
  await browser.close();

  ({ page, browser } = await open('orders', { poort, breed: 1280, hoog: 1100 }));
  const kies = page.locator('[data-testid=stMultiSelect]');
  await kies.locator('input').click();
  await page.getByRole('option').filter({ hasText: '90002' }).first().click(); await klaar(page);
  await page.keyboard.press('Escape');
  await page.getByText('Meldingen instellen').click(); await page.waitForTimeout(900);
  await page.mouse.move(2, 2);
  const uit = page.locator('[data-testid=stExpander]');
  await uit.scrollIntoViewIfNeeded();
  const a = await kies.boundingBox();
  await foto(page, 'inloggen-7', { stuk: page.locator('[data-testid=stVerticalBlock]').filter({ has: kies }).filter({ has: uit }).last(), marge: 8, nummers: [
    [kies.locator(':scope > div').last(), '1'], [uit.locator('summary'), '2'], [uit.locator('[data-testid=stCode]'), '3'],
  ] });
  await browser.close();

  ({ page, browser } = await open('planning', { poort, breed: 1280, hoog: 1300 }));
  await page.locator('[class*="st-key-"] button').filter({ hasText: 'Openen' }).first().click(); await klaar(page);
  const dlg = page.locator('[role=dialog]');
  await dlg.getByText('Volg deze order').scrollIntoViewIfNeeded();
  await page.mouse.move(2, 2);
  await foto(page, 'inloggen-8', { stuk: dlg, marge: 0, maxHoog: 640, nummers: [[dlg.locator('[data-testid=stCheckbox] label').filter({ hasText: 'Volg deze order' }), '1']] });
  await browser.close();
})();
