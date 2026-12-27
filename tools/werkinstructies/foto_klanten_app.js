// Plaatjes van de klantenapp (poort 8625: start_demo.sh 8625 klant@voorbeeld.nl klantenapp/app.py).
const path = require('path');
const { open, klaar, foto } = require(path.join(__dirname, 'plaatjes.js'));

(async () => {
  const { page, browser } = await open('', { poort: 8625, breed: 960, hoog: 2200, inloggen: false });
  await page.getByLabel('E-mailadres').fill('klant@voorbeeld.nl');
  await page.getByRole('textbox', { name: 'Wachtwoord' }).fill('voorbeeld-wachtwoord');
  await page.getByRole('button', { name: 'Inloggen' }).click(); await klaar(page);
  await foto(page, 'klanten-8', { stuk: page.locator('[data-testid=stMainBlockContainer]'), maxHoog: 1000 });
  const laatste = await page.locator('.ka-order').last().boundingBox();
  const contact = await page.locator('.ka-contact').boundingBox();
  await page.screenshot({ path: path.join(__dirname, 'plaatjes', 'klanten-9.jpg'), type: 'jpeg', quality: 78,
    clip: { x: laatste.x - 14, y: laatste.y - 14, width: laatste.width + 28, height: contact.y + contact.height - laatste.y + 28 } });
  await browser.close();
})();
