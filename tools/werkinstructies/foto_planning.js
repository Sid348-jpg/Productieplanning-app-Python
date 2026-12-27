// Plaatjes voor de werkinstructie Productieplanning.
// Draaien: eerst `start_demo.sh <poort> operator@voorbeeld.nl`, dan `node foto_planning.js operator`;
// daarna opnieuw starten als beheerder en `node foto_planning.js beheerder`. Poort: omgevingsvariabele POORT.
const { open, klaar, foto: maakFoto } = require('./plaatjes.js');
// Rand iets ruimer dan het onderdeel, zodat het rondje met het nummer geen tekst afdekt
const ruim = (loc) => ({ first: () => ({ boundingBox: async (o) => {
  const b = await loc.first().boundingBox(o);
  return b && { x: b.x - 14, y: b.y, width: b.width + 14, height: b.height };
} }) });
const foto = (page, naam, opties = {}) => maakFoto(page, naam, { ...opties, nummers: (opties.nummers || []).map(([l, n]) => [ruim(l), n]) });
const poort = Number(process.env.POORT || 8612);

const tegel = (page, sleutel) => page.locator(`.st-key-ks_klik_${sleutel}`);
const venster = (page) => page.locator('[role=dialog]').first();

async function planning(hoog = 1400) {
  const s = await open('planning', { poort, hoog });
  return s;
}
async function openTegel(page, sleutel) {
  await tegel(page, sleutel).locator('button').click();
  await venster(page).waitFor();
  await klaar(page);
}
async function kies(page, label, optie) {
  await page.getByRole('combobox', { name: new RegExp(label) }).first().click();
  await page.getByRole('option', { name: optie, exact: true }).click();
  await klaar(page);
}
async function typ(page, label, tekst) {
  const veld = venster(page).getByRole('combobox', { name: new RegExp(label) }).first();
  await veld.click();
  await veld.fill(tekst);
  await page.keyboard.press('Enter');
  await page.waitForTimeout(600);
}
async function knop(page, naam) {
  await venster(page).getByRole('button', { name: naam, exact: true }).click();
  await klaar(page);
}
const vak = (page, tekst) => venster(page).locator('[data-testid=stElementContainer]').filter({ hasText: tekst }).last();
const sluit = async (browser) => browser.close();

async function operator() {
  // Order starten
  let { page, browser } = await planning(1300);
  await openTegel(page, 'DR001_90009_001_F_1009_10');
  await typ(page, 'Operator', 'Jan Voorbeeld');
  await page.waitForTimeout(800);
  await foto(page, 'planning-5', { stuk: venster(page), marge: 6, maxHoog: 1280, nummers: [
    [venster(page).locator('[data-testid=stSelectbox]').nth(0), '1'],
    [venster(page).locator('[data-testid=stSelectbox]').nth(1), '2'],
    [venster(page).locator('[data-testid=stHorizontalBlock]').nth(0), '3'],
    [venster(page).getByRole('button', { name: 'Start order' }), '4']] });
  await sluit(browser);

  // Overgeslagen stap: wassen starten terwijl brootsen niet gestart is
  ({ page, browser } = await planning(1500));
  await openTegel(page, 'WAS001_90010_001_F_1010_10');
  await typ(page, 'Operator', 'Sara Voorbeeld');
  const reden = venster(page).getByRole('textbox', { name: /Reden overgeslagen/ });
  await reden.fill('Voorbeeld: brootsen is niet geboekt');
  await reden.press('Tab');
  await klaar(page);
  await foto(page, 'planning-6', { stuk: venster(page), marge: 6, maxHoog: 1480, nummers: [
    [venster(page).locator('[data-testid=stAlert]'), '1'],
    [venster(page).locator('[data-testid=stTextInput]'), '2'],
    [venster(page).getByRole('button', { name: 'Start order' }), '3']] });
  await knop(page, 'Start order');

  // Wassen gereedmelden (de order die net gestart is)
  await openTegel(page, 'WAS001_90010_001_F_1010_10');
  await knop(page, 'Stop order');
  await knop(page, 'Ja');
  await venster(page).getByText('Aantal gewassen producten').waitFor();
  const aantal = venster(page).getByRole('spinbutton', { name: /Aantal gewassen/ });
  await aantal.fill('80');
  await aantal.press('Tab');
  await page.waitForTimeout(500);
  await foto(page, 'planning-9', { stuk: venster(page), marge: 6 });
  await knop(page, 'Opslaan');
  await sluit(browser);

  // Stoppen, niet gereed
  ({ page, browser } = await planning(2200));
  await openTegel(page, 'DR004_90002_001_F_1002_10');
  await knop(page, 'Stop order');
  await knop(page, 'Nee');
  await venster(page).getByText('Alleen deze keer gemaakt').click();
  await klaar(page);
  const stuks = venster(page).getByRole('spinbutton', { name: /Aantal stuks/ });
  await stuks.fill('50');
  await stuks.press('Tab');
  await klaar(page);
  const kaart = venster(page).locator('[data-testid=stVerticalBlock]').filter({ has: page.getByText('Gestart op') }).last();
  await foto(page, 'planning-7', { stuk: venster(page), marge: 6, maxHoog: 1066, nummers: [
    [venster(page).locator('[data-testid=stCheckbox]'), '1'],
    [venster(page).locator('[data-testid=stRadio]'), '2'],
    [venster(page).locator('[data-testid=stNumberInput]'), '3'],
    [venster(page).getByRole('button', { name: 'Stop order (niet gereed)' }), '4']] });
  await knop(page, 'Stop order (niet gereed)');
  await sluit(browser);

  // Gereedmelden met afkeur en meetrapport
  ({ page, browser } = await planning(2400));
  await openTegel(page, 'DR0043_90003_001_F_1003_10');
  await knop(page, 'Stop order');
  await knop(page, 'Ja');
  await venster(page).getByText('Werkelijke tijden').waitFor();
  await typ(page, '1e productcontrole', 'Anna Voorbeeld');
  await venster(page).getByRole('spinbutton', { name: /Aantal goede/ }).fill('148');
  await venster(page).getByRole('combobox', { name: /Oorzaak 1/ }).click();
  await page.getByRole('option', { name: 'Instellen machine', exact: true }).click();
  await venster(page).getByRole('spinbutton', { name: 'Aantal', exact: true }).first().fill('2');
  await venster(page).getByRole('textbox', { name: /Insteltijd/ }).fill('90');
  await venster(page).getByRole('textbox', { name: /Cyclustijd/ }).fill('420');
  await typ(page, 'Insteller', 'Jan Voorbeeld');
  await venster(page).locator('input[type=file]').setInputFiles({ name: 'meetrapport-voorbeeld.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4 voorbeeld') });
  await klaar(page);
  await knop(page, '➕ Nog een oorzaak toevoegen');
  await page.waitForTimeout(800);
  await foto(page, 'planning-8', { stuk: venster(page), marge: 6, maxHoog: 2300, nummers: [
    [venster(page).locator('[data-testid=stNumberInput]').first(), '1'],
    [venster(page).getByRole('button', { name: /Nog een oorzaak/ }), '2'],
    [venster(page).getByRole('textbox', { name: /Insteltijd/ }), '3'],
    [venster(page).locator('[data-testid=stFileUploader]'), '4'],
    [venster(page).locator('[data-testid=stCheckbox]'), '5'],
    [venster(page).getByRole('button', { name: 'Opslaan' }), '6']] });
  await knop(page, 'Opslaan');
  await sluit(browser);
}


// Gebied van meerdere onderdelen samen (van het eerste tot en met het laatste)
const samen = (...delen) => ({
  first() { return this; },
  scrollIntoViewIfNeeded: async () => {},
  boundingBox: async () => {
    const b = [];
    for (const d of delen) b.push(await d.boundingBox());
    const x = Math.min(...b.map((v) => v.x)), y = Math.min(...b.map((v) => v.y));
    return { x, y, width: Math.max(...b.map((v) => v.x + v.width)) - x, height: Math.max(...b.map((v) => v.y + v.height)) - y };
  },
});
const blok = (page, sleutel) => page.locator(`.st-key-${sleutel}`);
const filterrij = (page) => page.locator('[data-testid=stHorizontalBlock]').filter({ hasText: 'Machinegroep' }).first();

async function overzicht() {
  // Overzicht (groep Vertanden gekozen, zodat de pagina kort is)
  let { page, browser } = await planning(2300);
  await kies(page, 'Machinegroep', 'D - Vertanden');
  const kop = page.locator('[data-testid=stCaptionContainer]').filter({ hasText: 'Laatst bijgewerkt' });
  const capa = page.getByRole('heading', { name: 'Capaciteit per week' });
  const nu = page.locator('.stHtml, [data-testid=stHtml]').filter({ hasText: 'Nu in storing' }).first();
  const kaarten = page.locator('.ks-raster').first();
  const klaarblok = blok(page, 'ks_kaart_m_klaar_vertanden');
  const machine = blok(page, 'ks_kaart_m_VT002');
  await foto(page, 'planning-1', { stuk: samen(kop, machine), maxHoog: 2000, marge: 34, nummers: [
    [kop, '1'], [nu, '2'], [kaarten, '3'], [filterrij(page), '4'], [klaarblok, '5'], [machine, '6']] });
  await sluit(browser);

  // Capaciteit per week
  ({ page, browser } = await planning(1600));
  const raster = page.locator('.ks-raster').first();
  const eerste = raster.locator('.ks-kaart').first();
  await foto(page, 'planning-2', { stuk: samen(page.getByRole('heading', { name: 'Capaciteit per week' }), raster.locator('.ks-kaart').nth(3)), nummers: [
    [page.locator('[data-testid=stHtml], .stHtml').filter({ hasText: 'onder 85%' }).last(), '1'],
    [page.locator('[data-testid=stHtml], .stHtml').filter({ hasText: 'Nu in storing' }).first(), '2'],
    [eerste.locator('.ks-kaartkop'), '3'], [eerste.locator('.ks-wk .tekst').first(), '4']], marge: 34 });
  await sluit(browser);

  // Filteren op groep en machine
  ({ page, browser } = await planning(2300));
  await kies(page, 'Machinegroep', 'A - Draaien');
  await kies(page, 'Machine$', 'Sprint 65-2/3');
  const m = blok(page, 'ks_kaart_m_DR0042');
  await foto(page, 'planning-3', { stuk: samen(page.locator('.ks-raster').first(), m), maxHoog: 1600, marge: 30, nummers: [
    [page.locator('[data-testid=stSelectbox]').nth(0), '1'], [page.locator('[data-testid=stSelectbox]').nth(1), '2'],
    [filterrij(page).locator('[data-testid=stColumn]').nth(2), '3'],
    [tegel(page, 'DR0042_90020_001_F_1001_10'), '4']] });
  await sluit(browser);
}

async function tegels() {
  // Een ordertegel lezen (na de acties hierboven, zodat er meer te zien is)
  const { page, browser } = await planning(2300);
  const m = blok(page, 'ks_kaart_m_DR004');
  await m.scrollIntoViewIfNeeded();
  const t1 = tegel(page, 'DR004_90002_001_F_1002_10');
  const t2 = tegel(page, 'DR004_90010_001_F_1010_10');
  await foto(page, 'planning-4', { stuk: m, nummers: [
    [m.locator('.ks-kaartkop'), '1'], [samen(t1.locator('.ks-art'), t1.locator('.ks-sub')), '2'],
    [t1.locator('.ks-pillen'), '3'], [t1.locator('.ks-chips'), '4'], [t2.locator('.ks-pillen'), '5']] });
  await sluit(browser);
}

async function beheerder() {
  // Prio aanpassen
  let { page, browser } = await planning(2000);
  await openTegel(page, 'DR004_90010_001_F_1010_10');
  await venster(page).getByRole('button', { name: 'Prio 1', exact: true }).or(venster(page).getByRole('radio', { name: 'Prio 1', exact: true })).first().click();
  await klaar(page);
  const prio = venster(page).getByRole('heading', { name: /Prio op deze machine/ });
  const opslaan = venster(page).getByRole('button', { name: 'Prio opslaan' });
  await foto(page, 'planning-10', { stuk: samen(venster(page).getByText('Productieorder 90010/001'), opslaan), marge: 34, nummers: [
    [venster(page).locator('[data-testid=stButtonGroup]'), '1'], [opslaan, '2']] });
  await sluit(browser);

  // Klaar om te vertanden
  ({ page, browser } = await planning(2300));
  await kies(page, 'Machinegroep', 'D - Vertanden');
  const kb = blok(page, 'ks_kaart_m_klaar_vertanden');
  await foto(page, 'planning-11', { stuk: kb });
  await sluit(browser);

  // Boekingen wijzigen of verwijderen
  ({ page, browser } = await planning(3000));
  await openTegel(page, 'DR0042_90001_001_F_1001_10');
  await venster(page).getByText('Boekingen wijzigen of verwijderen').click();
  await klaar(page);
  const sw = venster(page).locator('[data-testid=stCheckbox]').filter({ hasText: 'Boekingen wijzigen' });
  const boek = venster(page).getByText('Start/stop-boekingen', { exact: true });
  const laatste = venster(page).getByRole('button', { name: /Verwijderen/ }).last();
  await foto(page, 'planning-12', { stuk: samen(sw, laatste), marge: 22, maxHoog: 1400, nummers: [
    [sw, '1'], [venster(page).getByRole('button', { name: /Wijzigen$/ }).first(), '2'],
    [venster(page).getByRole('button', { name: /Verwijderen/ }).last(), '3']] });

  // Gereedmelding verwijderen
  await knop(page, 'Gereedmelding verwijderen');
  const groen = venster(page).getByText('Deze bewerking is gereedgemeld');
  const ja = venster(page).getByRole('button', { name: 'Ja, verwijderen' });
  await foto(page, 'planning-13', { stuk: samen(venster(page).locator('[data-testid=stAlert]').first(), ja), marge: 34, nummers: [
    [venster(page).locator('[data-testid=stAlert]').nth(1), '1'], [venster(page).locator('[data-testid=stRadio]'), '2'], [ja, '3']] });
  await sluit(browser);

  // Order volgen
  ({ page, browser } = await planning(2000));
  await openTegel(page, 'DR005_90012_001_F_1012_10');
  await venster(page).getByText('Volg deze order').click();
  await klaar(page);
  await venster(page).getByText('Meldingen instellen').click();
  await page.waitForTimeout(1200);
  const uitleg = venster(page).locator('[data-testid=stExpander]');
  await foto(page, 'planning-14', { stuk: samen(venster(page).getByText('Productieorder 90012/001'), uitleg), marge: 34, nummers: [
    [venster(page).locator('[data-testid=stCheckbox]').first(), '1'], [uitleg, '2']] });
  await sluit(browser);
}

(async () => {
  if (process.argv[2] === 'operator') { await overzicht(); await operator(); await tegels(); }
  if (process.argv[2] === 'overzicht') await overzicht();
  if (process.argv[2] === 'beheerder') await beheerder();
})();
