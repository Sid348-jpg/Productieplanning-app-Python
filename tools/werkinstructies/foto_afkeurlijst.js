const { open, klaar, foto } = require('./plaatjes.js');
(async () => {
  const { page, browser } = await open('beheer', { poort: 8616, hoog: 1300 });
  const k = page.locator('.st-key-ks_kaart_bh_afkeurlijsten');
  await k.locator('input[type=file]').setInputFiles(__dirname + '/uit/imports/AfkeurLijst_Sprints_voorbeeld.xlsx'); await klaar(page);
  await k.locator('summary').first().click().catch(() => {}); await page.waitForTimeout(1500);
  console.log((await k.innerText()).replace(/\n+/g, ' | '));
  await foto(page, 'gegevensbeheer-5', { stuk: k });
  await browser.close();
})();
