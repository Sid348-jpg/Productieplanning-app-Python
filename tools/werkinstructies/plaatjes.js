// Hulp bij het maken van plaatjes voor de werkinstructies (demo-app, zie README.md).
// const { open, klaar, foto } = require('<pad>/plaatjes.js');
const path = require('path');
const { chromium, devices } = require('playwright');
const MAP = path.join(__dirname, 'plaatjes');

// Opent een pagina van de demo-app, al ingelogd. pagina = naam uit de adresbalk ('' = Dashboard).
async function open(pagina = '', { poort = 8601, breed = 1280, hoog = 900, telefoon = false, inloggen = true } = {}) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext(telefoon ? { ...devices['iPhone 13'], locale: 'nl-NL' }
    : { viewport: { width: breed, height: hoog }, deviceScaleFactor: 1.5, locale: 'nl-NL' });
  const url = `http://localhost:${poort}`;
  if (inloggen) await ctx.addCookies([{ name: 'pp_inlog', value: 'demo', url }]);
  const page = await ctx.newPage();
  await page.goto(`${url}/${pagina}`);
  await klaar(page);
  return { page, browser };
}

// Wacht tot de app klaar is met laden.
async function klaar(page) {
  await page.waitForTimeout(700);
  await page.waitForFunction(() => {
    const app = document.querySelector('[data-testid=stApp]');
    return app && app.getAttribute('data-test-script-state') !== 'running' && document.querySelector('[data-testid=stMain]')
      && !document.querySelector('[data-testid=stSkeleton], [data-testid=stSpinner]');
  }, null, { timeout: 40000 }).catch(() => console.log('LET OP: pagina bleef laden'));
  await page.waitForTimeout(1500);
  await page.waitForFunction(() => !document.querySelector('[data-testid=stSkeleton]')
    && ![...document.querySelectorAll('[data-testid=stApp]')].some(a => a.getAttribute('data-test-script-state') === 'running'), null, { timeout: 20000 }).catch(() => {});
  const fout = await page.locator('[data-testid=stException]').allInnerTexts();
  if (fout.length) console.log('FOUT OP PAGINA:', fout.join('\n').slice(0, 600));
}

// Plaatje bewaren als plaatjes/<naam>.jpg.
//   nummers: [[locator, '1'], ...]  rood rondje met nummer linksboven op dat onderdeel, plus rode rand
//   stuk: locator  alleen dit deel van de pagina;  marge: ruimte eromheen;  maxHoog: hoogte afkappen
async function foto(page, naam, { nummers = [], stuk = null, marge = 14, maxHoog = 1100 } = {}) {
  if (stuk) await stuk.scrollIntoViewIfNeeded();
  await page.waitForTimeout(250);
  const vakken = [];
  for (const [loc, nr] of nummers) {
    const v = await loc.first().boundingBox({ timeout: 4000 }).catch(() => null);
    if (v) vakken.push({ ...v, nr }); else console.log(`${naam}: nummer ${nr} niet gevonden`);
  }
  await page.evaluate((vakken) => {
    for (const v of vakken) {
      const r = document.createElement('div'); r.className = 'wi-nr';
      r.style.cssText = `position:fixed;left:${v.x - 4}px;top:${v.y - 4}px;width:${v.width + 8}px;height:${v.height + 8}px;border:3px solid #D0323A;border-radius:8px;z-index:9999999;pointer-events:none;box-sizing:border-box`;
      const b = document.createElement('div'); b.textContent = v.nr;
      b.style.cssText = `position:absolute;left:${v.x < 16 ? 0 : -14}px;top:${v.y < 16 ? 0 : -14}px;width:28px;height:28px;border-radius:50%;background:#D0323A;color:#fff;font:700 16px/28px Arial;text-align:center;box-shadow:0 0 0 2px #fff`;
      r.appendChild(b); document.body.appendChild(r);
    }
  }, vakken);
  const scherm = page.viewportSize();
  let clip;
  if (stuk) {
    const b = await stuk.boundingBox();
    const x = Math.max(0, b.x - marge), y = Math.max(0, b.y - marge);
    clip = { x, y, width: Math.min(scherm.width - x, b.width + marge * 2), height: Math.min(scherm.height - y, b.height + marge * 2, maxHoog) };
  }
  await page.screenshot({ path: path.join(MAP, `${naam}.jpg`), type: 'jpeg', quality: 78, clip });
  await page.evaluate(() => document.querySelectorAll('.wi-nr').forEach(e => e.remove()));
  console.log('bewaard:', `${naam}.jpg`);
}
module.exports = { open, klaar, foto };
