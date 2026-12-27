const path = require('path');
const { execFileSync } = require('child_process');
const { open, klaar, foto } = require('./plaatjes.js');
const TMP = __dirname + '/uit';
(async () => {
  const { page, browser } = await open('finance_uurtarief', { poort: 8616, hoog: 1300 });
  const main = page.locator('[data-testid=stMain]');
  const tab = async (n) => { await page.getByRole('tab', { name: n }).click(); await page.waitForTimeout(1200); };
  const paneel = () => page.locator('[role=tabpanel]:visible').first();
  const knop = (n) => main.getByRole('button', { name: n });
  const uitklap = (t) => main.locator('[data-testid=stExpander]').filter({ hasText: t });
  await foto(page, 'machine-uurtarieven-1', { nummers: [
    [uitklap('Hoe wordt het uurtarief'), '1'], [knop('Opslaan'), '2'],
    [uitklap('Werken met Excel'), '3'], [main.getByRole('tablist'), '4']] , maxHoog: 1300});
  await tab('2. Personeel');
  await page.setViewportSize({ width: 1280, height: 1500 }); await page.waitForTimeout(800);
  await foto(page, 'machine-uurtarieven-2', { stuk: paneel(), maxHoog: 1300 });
  await tab('3. Overhead');
  await page.setViewportSize({ width: 1280, height: 2600 }); await page.waitForTimeout(1500);
  const uitk = paneel().getByRole('heading', { name: 'Uitkomst overhead' });
  const vak = await uitk.boundingBox(); const p = await paneel().boundingBox();
  await page.screenshot({ path: 'plaatjes/machine-uurtarieven-3.jpg', type: 'jpeg', quality: 78, clip: { x: p.x - 10, y: p.y - 5, width: p.width + 20, height: 820 } });
  await page.screenshot({ path: 'plaatjes/machine-uurtarieven-4.jpg', type: 'jpeg', quality: 78, clip: { x: p.x - 10, y: vak.y - 10, width: p.width + 20, height: p.y + p.height - vak.y + 15 } });
  await page.setViewportSize({ width: 1280, height: 1100 });
  await tab('4. Gegevens per bewerkingsplaats');
  await foto(page, 'machine-uurtarieven-5', { stuk: paneel() });
  await tab('5. Uitkomst');
  await page.setViewportSize({ width: 1280, height: 1700 }); await page.waitForTimeout(1500);
  const keus = paneel().locator('[data-testid=stSelectbox]');
  await keus.locator('div[data-baseweb=select], [role=combobox]').first().click();
  await page.keyboard.type('DR004 -'); await page.keyboard.press('Enter'); await klaar(page);
  const p5 = await paneel().boundingBox();
  const kop = await paneel().getByRole('heading', { name: 'Opbouw per bewerkingsplaats' }).boundingBox();
  await page.screenshot({ path: 'plaatjes/machine-uurtarieven-6.jpg', type: 'jpeg', quality: 78, clip: { x: p5.x - 10, y: p5.y - 5, width: p5.width + 20, height: kop.y - p5.y - 5 } });
  await page.screenshot({ path: 'plaatjes/machine-uurtarieven-7.jpg', type: 'jpeg', quality: 78, clip: { x: p5.x - 10, y: kop.y - 10, width: p5.width + 20, height: p5.y + p5.height - kop.y + 15 } });
  console.log(await paneel().innerText());
  // Excel downloaden, aanpassen en weer uploaden
  await page.setViewportSize({ width: 1280, height: 1100 });
  await uitklap('Werken met Excel').locator('summary').click(); await page.waitForTimeout(800);
  const [dl] = await Promise.all([page.waitForEvent('download'), knop('Download Excel').click()]);
  const bron = path.join(TMP, 'tarief.xlsx'); const doel = path.join(TMP, 'machine-uurtarieven.xlsx');
  await dl.saveAs(bron);
  execFileSync('python3', ['-c', `
import openpyxl,sys
wb=openpyxl.load_workbook(sys.argv[1]); ws=wb['Algemeen']
for r in ws.iter_rows(min_row=2):
    if str(r[0].value).startswith('Stroomprijs'): r[1].value=0.3
ws=wb['Personeel']; ws.append(['Medewerker 8','B - Eisele - Emag',2900,10,8,30,1500])
wb.save(sys.argv[2])
`, bron, doel]);
  await uitklap('Werken met Excel').locator('input[type=file]').setInputFiles(doel); await klaar(page);
  await foto(page, 'machine-uurtarieven-8', { stuk: uitklap('Werken met Excel'), nummers: [
    [knop('Download Excel'), '1'], [uitklap('Werken met Excel').locator('[data-testid=stFileUploader]'), '2'],
    [knop('Akkoord: vervangen'), '3'], [knop('Alleen aanvullen'), '4']] });
  await knop('Akkoord: vervangen').click(); await klaar(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  const b = await knop('Opslaan').first().boundingBox();
  await page.screenshot({ path: 'plaatjes/machine-uurtarieven-9.jpg', type: 'jpeg', quality: 78, clip: { x: b.x - 15, y: b.y - 10, width: 830, height: 260 } });
  await browser.close();
})();
