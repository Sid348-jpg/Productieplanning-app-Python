// Telefoonproef zoals Streamlit Cloud op een iPhone (beginscherm-app): de app staat in een
// kader dat meegroeit met de inhoud. Meet of de achtergrond verspringt en of er iets in
// de inhoud verschuift terwijl de pagina laadt.
// Gebruik: node kader.js <map voor schermafbeeldingen> [pagina]
const { chromium, devices } = require('playwright');
const http = require('http');
const URL = 'http://localhost:8599';
const MAP = process.argv[2];
const PAGINA = process.argv[3] || '';
const KADER = `<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0"><iframe id="f" src="${URL}/${PAGINA}" style="width:100%;height:664px;border:0;display:block" scrolling="no"></iframe>
<script>setInterval(() => { try { const d = document.getElementById('f').contentDocument;
  const m = d.querySelector('[data-testid=stMain]'); document.getElementById('f').style.height = Math.max(664, m ? m.scrollHeight : 0) + 'px';
} catch (e) {} }, 50);</script></body></html>`;
(async () => {
  const server = http.createServer((_q, r) => { r.setHeader('content-type', 'text/html'); r.end(KADER); }).listen(8600);
  const browser = await chromium.launch({ args: ['--disable-web-security'] });
  const ctx = await browser.newContext({ ...devices['iPhone 13'], deviceScaleFactor: 1 });
  await ctx.addCookies([{ name: 'pp_inlog', value: 'nep', url: URL }]);
  // Een iPhone heeft geen schuifbalk die ruimte inneemt; de nagebootste browser wel.
  await ctx.addInitScript(() => {
    if (location.port !== '8599') return;
    const stijl = document.createElement('style');
    stijl.textContent = '*::-webkit-scrollbar { display: none !important; }';
    document.documentElement.appendChild(stijl);
  });
  const page = await ctx.newPage();
  await page.goto('http://localhost:8600/');
  let hoogte = '';
  let nr = 0;
  // Een schermafbeelding van de rechterrand (alleen achtergrond) bij elke nieuwe hoogte
  for (let i = 0; i < 60; i++) {
    await page.waitForTimeout(250);
    const h = await page.evaluate(() => document.getElementById('f').style.height);
    if (h !== hoogte) {
      hoogte = h;
      await page.screenshot({ path: `${MAP}/rand${nr++}.png`, clip: { x: 378, y: 120, width: 12, height: 500 } });
    }
  }
  // Alleen verschuivingen die je op het eerste scherm (664 pixels hoog) ziet
  const app = page.frames().find(f => f.url().startsWith(URL) && !f.url().includes('/component/'));
  const verschuivingen = await app.evaluate(() => new Promise(klaar => {
    let totaal = 0;
    const zichtbaar = r => r.width > 0 && r.height > 0 && r.y < 664 && r.y + r.height > 0;
    new PerformanceObserver(l => {
      for (const e of l.getEntries()) {
        if ((e.sources || []).some(b => zichtbaar(b.previousRect) && zichtbaar(b.currentRect))) totaal += e.value;
      }
    }).observe({ type: 'layout-shift', buffered: true });
    setTimeout(() => klaar(totaal), 200);
  }));
  console.log('kader groeide naar:', hoogte, '| schermafbeeldingen:', nr);
  console.log('inhoud verspringt op het eerste scherm (layout shift, lager is beter, mag niet hoger worden):', verschuivingen.toFixed(3));
  await browser.close();
  server.close();
})();
