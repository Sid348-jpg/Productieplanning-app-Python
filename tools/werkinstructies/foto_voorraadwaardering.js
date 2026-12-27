const fs = require('fs');
const { open, klaar, foto } = require('./plaatjes.js');
const TMP = __dirname + '/uit';
// verzonnen voorraadrapport in vaste kolommen
const rij = (a, o, v, k) => a.padEnd(16) + o.padEnd(32) + v.padEnd(12) + k;
const regels = [rij('Artikel nummer', 'Artikel Omschrijving', 'Voorraad', 'Kostprijs'),
  ...[['F.1001.10', 'Voorbeeld as 40 mm', '100', '€ 12,0000'], ['F.1002.10', 'Voorbeeld tandwiel z=32', '80', '€ 14,2500'],
    ['F.1003.10', 'Voorbeeld wormwiel', '50', '€ 18,0000'], ['P.GW10.VB1', 'GW10 voorbeeldmotor', '6', '€ 110,0000'],
    ['P.THG40.R1', 'THG40 voorbeeldheugel', '48', '€ 26,0000'], ['E.2001.10', 'Ruw gietwerk huis', '180', '€ 12,0000'],
    ['S.3001', 'Voorbeeld schroef M8', '5000', '€ 0,0600'], ['S.3002', 'Voorbeeld moer M8', '-20', '€ 0,0400'],
    ['S.3003', 'Voorbeeld ring M8', '3000', '€ 0,0000']].map(r => rij(...r))];
fs.writeFileSync(`${TMP}/voorraadrapport_voorbeeld.txt`, regels.join('\n') + '\n');
const ruim = (l) => ({ first: () => ({ boundingBox: async () => { const b = await l.first().boundingBox(); return b && { x: b.x - 12, y: b.y - 4, width: b.width + 16, height: b.height + 8 }; } }) });
(async () => {
  const { page, browser } = await open('finance_voorraadwaarde', { poort: 8616, hoog: 1500 });
  const main = page.locator('[data-testid=stMain]');
  const t = (s) => main.getByText(s).first();
  const tegels = main.locator('[data-testid=stHorizontalBlock]').filter({ has: page.locator('[data-testid=stMetric]') });
  await foto(page, 'voorraadwaardering-1', { maxHoog: 1500, nummers: [
    [ruim(main.locator('[data-testid=stExpander]')), '1'], [ruim(t('Bron:')), '2'],
    [ruim(main.locator('[data-testid=stHorizontalBlock]').filter({ hasText: 'Artikelgroep (begin' })), '3'],
    [ruim(tegels), '4'], [ruim(main.getByRole('heading', { name: 'Per artikelgroep' })), '5'], [ruim(main.getByRole('heading', { name: 'Per artikel', exact: true })), '6']] });
  console.log(await main.innerText());
  await page.setViewportSize({ width: 1280, height: 1300 });
  await main.getByRole('heading', { name: 'Per artikel', exact: true }).scrollIntoViewIfNeeded();
  await page.mouse.move(700, 600); await page.mouse.wheel(0, 2000); await page.waitForTimeout(800);
  const k = await main.getByRole('heading', { name: 'Per artikel', exact: true }).boundingBox();
  const d = await main.getByRole('button', { name: 'Download als CSV' }).boundingBox();
  await page.screenshot({ path: 'plaatjes/voorraadwaardering-2.jpg', type: 'jpeg', quality: 78, clip: { x: k.x - 10, y: k.y - 8, width: 1265 - k.x, height: d.y + d.height - k.y + 20 } });
  // rapport inlezen
  await page.mouse.wheel(0, -5000); await page.waitForTimeout(500);
  const exp = main.locator('[data-testid=stExpander]');
  await exp.locator('summary').click(); await page.waitForTimeout(600);
  await exp.locator('input[type=file]').setInputFiles(`${TMP}/voorraadrapport_voorbeeld.txt`); await klaar(page);
  await foto(page, 'voorraadwaardering-3', { stuk: exp });
  await main.getByRole('button', { name: 'Opslaan als voorraadrapport' }).click(); await klaar(page);
  await page.reload(); await klaar(page);
  await page.setViewportSize({ width: 1280, height: 1100 }); await page.waitForTimeout(800);
  const b = await t('Bron:').boundingBox();
  const g = await main.getByRole('heading', { name: 'Per artikelgroep' }).boundingBox();
  await page.screenshot({ path: 'plaatjes/voorraadwaardering-4.jpg', type: 'jpeg', quality: 78, clip: { x: b.x - 10, y: b.y - 8, width: 1265 - b.x, height: g.y - b.y + 420 } });
  console.log(await main.innerText());
  await browser.close();
})();
