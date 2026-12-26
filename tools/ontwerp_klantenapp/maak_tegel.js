// Maakt de app-tegels van de klantenapp (klantenapp/static). Alleen nodig als het ontwerp wijzigt.
// Starten vanuit de projectmap, met Playwright en het lettertype Inter: node tools/ontwerp_klantenapp/maak_tegel.js
const path = require("path");
const { chromium } = require("playwright");

const ROOD = "#D0323A";
// De G uit assets/logo.png, nagetekend zodat hij op elk formaat scherp is
const G = "M845 322C775 262 690 232 588 232C385 232 240 375 240 578C240 780 375 922 562 922C660 922 745 875 795 795"
    + "V880Q795 910 822 910H912V555Q912 544 900 544H585V630Q585 662 620 662H715C690 730 635 774 565 774"
    + "C465 774 401 700 401 580C401 450 475 365 590 365C645 365 690 378 735 405Q775 427 798 397Z";
const ring = (y, schaal) => `<g transform="translate(256 ${y}) scale(${schaal})">
    <circle r="122" fill="#fff" stroke="${ROOD}" stroke-width="11"/>
    <path transform="scale(.2174) translate(-576 -577)" d="${G}" fill="${ROOD}"/></g>`;
const tegel = (hoek) => `<rect width="512" height="512" rx="${hoek}" fill="#fff"/>${ring(195, 1)}
    <text x="256" y="412" font-family="Inter" font-weight="700" font-size="80" fill="#222" text-anchor="middle">Klant</text>`;

const BESTANDEN = [
    ["tegel-apple-180.png", 180, tegel(0)],       // Apple rondt de hoeken zelf af
    ["tegel-android-512.png", 512, tegel(0)],     // Android snijdt zelf een rondje of vierkant uit
    ["tegel-192.png", 192, tegel(28)],
    ["tegel-512.png", 512, tegel(28)],
    ["tegel-klein-48.png", 48, ring(256, 2)],     // taakbalk en tabblad: zonder "Klant" (onleesbaar)
    ["tegel-klein-96.png", 96, ring(256, 2)],
];

(async () => {
    const browser = await chromium.launch();
    const pagina = await browser.newPage();
    for (const [naam, maat, inhoud] of BESTANDEN) {
        await pagina.setViewportSize({ width: maat, height: maat });
        await pagina.setContent(`<style>body{margin:0}svg{display:block}</style>
            <svg viewBox="0 0 512 512" width="${maat}" height="${maat}">${inhoud}</svg>`);
        await pagina.evaluate(() => document.fonts.ready);
        await pagina.screenshot({ path: path.join("klantenapp", "static", naam), omitBackground: true });
    }
    await browser.close();
})();
