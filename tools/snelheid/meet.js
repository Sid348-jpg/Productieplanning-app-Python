// Opent een pagina op een nagebootste iPhone en meet: hoe vaak de pagina opnieuw wordt
// opgebouwd, hoe lang dat duurt, of er iets verspringt en of er iets vaag wordt.
// Gebruik: node meet.js [pagina], bijv. node meet.js  of  node meet.js orders
const { chromium, devices } = require('playwright');
const URL = 'http://localhost:8599';
const PAGINA = process.argv[2] || '';
const INIT = `
window.__log = []; const t0 = performance.now();
const L = (s) => window.__log.push([Math.round(performance.now() - t0), s]);
new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.value > 0.01) L('VERSPRINGT ' + e.value.toFixed(3)); })
  .observe({ type: 'layout-shift', buffered: true });
let bezig = false, vaag = 0;
setInterval(() => {
  const b = !!document.querySelector('[data-testid=stStatusWidgetRunningIcon], [data-testid=stStatusWidgetRunningManIcon]')
    || /Running/i.test(document.querySelector('[data-testid=stStatusWidget]')?.innerText || '');
  if (b !== bezig) { bezig = b; L(b ? 'BEZIG begin' : 'BEZIG eind'); }
  const v = [...document.querySelectorAll('[data-stale=true]')].filter(e => getComputedStyle(e).opacity < 0.9).length;
  if ((v > 0) !== (vaag > 0)) L('VAAG ' + v); vaag = v;
}, 20);`;
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ ...devices['iPhone 13'], deviceScaleFactor: 1 });
  await ctx.addCookies([{ name: 'pp_inlog', value: 'nep', url: URL }]);
  await ctx.addInitScript(INIT);
  const page = await ctx.newPage();
  let berichten = 0;
  page.on('websocket', w => w.on('framesent', () => berichten++));
  await page.goto(URL + '/' + PAGINA);
  await page.waitForTimeout(15000);
  for (const [ms, s] of await page.evaluate(() => window.__log)) console.log(String(ms).padStart(6), 'ms', s);
  console.log('keer opgebouwd bij openen:', berichten, '(1 is goed)');
  console.log('foutmeldingen op de pagina:', await page.locator('[data-testid=stException]').count());
  await browser.close();
})();
