"""
Klikbare tekening: toont HTML uit utils/stelling_tekening.py en geeft door waar op getikt is.
Zelfde onderdeel als in de logistiek-app (utils/klikbaar.py).
"""

import streamlit as st

from utils.stelling_tekening import CSS

# De HTML komt alleen uit utils/stelling_tekening.py; teksten uit de database zijn daar
# met escape() onschadelijk gemaakt.
JS = """
// Zoomen met knoppen (+ / - / terug): op iPhone/iPad staat knijp-zoomen in de app uit (app.py).
// Ingezoomd blijft het vak even hoog als zonder zoom; je schuift erin met een vinger, de pagina groeit niet.
const ZOOM = [1, 1.5, 2, 3];

function zetZoom(vak, stap) {
    const rekvak = vak.querySelector('.rekvak');
    const svg = rekvak && rekvak.querySelector('svg');
    if (!svg) return;
    if (!vak._basis) vak._basis = parseFloat(svg.style.minWidth) || 0;
    const oud = ZOOM[vak._zoom || 0];
    stap = Math.max(0, Math.min(ZOOM.length - 1, stap));
    const z = ZOOM[stap];
    // midden van wat je ziet onthouden, zodat het na het zoomen in beeld blijft
    const mx = (rekvak.scrollLeft + rekvak.clientWidth / 2) / oud;
    const my = (rekvak.scrollTop + rekvak.clientHeight / 2) / oud;
    if (stap > 0 && !rekvak.style.height) rekvak.style.height = rekvak.clientHeight + 'px';
    if (stap === 0) rekvak.style.height = '';
    rekvak.style.overflowY = stap > 0 ? 'auto' : '';
    svg.style.width = (z * 100) + '%';
    svg.style.minWidth = (vak._basis * z) + 'px';
    rekvak.scrollLeft = mx * z - rekvak.clientWidth / 2;
    rekvak.scrollTop = my * z - rekvak.clientHeight / 2;
    vak._zoom = stap;
    const knop = vak.querySelectorAll('.zoomknoppen button');
    if (knop.length === 3) {
        knop[0].disabled = stap === ZOOM.length - 1;
        knop[1].disabled = stap === 0;
        knop[2].disabled = stap === 0;
    }
}

function maakZoom(vak) {
    if (!vak.querySelector('.rekvak svg')) return;
    const balk = document.createElement('div');
    balk.className = 'zoomknoppen';
    [['+', 'Inzoomen', 1], ['\u2212', 'Uitzoomen', -1], ['\u21ba', 'Terug naar normaal', 0]].forEach(([t, uitleg, r]) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.textContent = t;
        b.title = uitleg;
        b.setAttribute('aria-label', uitleg);
        b.onclick = (e) => {
            e.stopPropagation();
            zetZoom(vak, r === 0 ? 0 : (vak._zoom || 0) + r);
        };
        balk.appendChild(b);
    });
    vak.prepend(balk);  // boven de tekening, niet erop
    const stap = vak._zoom || 0;
    vak._zoom = 0;
    if (stap) requestAnimationFrame(() => zetZoom(vak, stap));  // zoom blijft na het opnieuw tekenen
    else zetZoom(vak, 0);
}

export default function(component) {
    const { data, setTriggerValue, parentElement } = component;
    let vak = parentElement.querySelector('.tekening');
    if (!vak) {
        vak = document.createElement('div');
        vak.className = 'tekening';
        parentElement.appendChild(vak);
    }
    // Alleen opnieuw tekenen als de tekening echt veranderd is: anders flitste de hele
    // tekening (en begonnen de robots opnieuw) bij elke keer dat de pagina herlaadt.
    if (vak._getekend !== data) {
        vak.innerHTML = data;
        vak._getekend = data;
        vak._basis = null;
        maakZoom(vak);
    }
    // Plattegrond op telefoon/tablet: één keer in het midden beginnen (niet helemaal links).
    // Alleen de eerste keer, zodat het beeld niet terugspringt als iemand al opzij geschoven heeft.
    const midden = () => {
        const r = vak.querySelector('.rekvak[data-midden]');
        if (!r || vak._gecentreerd) return;
        if (r.clientWidth > 0 && r.scrollWidth > 0) {
            r.scrollLeft = (r.scrollWidth - r.clientWidth) / 2;
            vak._gecentreerd = true;
        } else {
            requestAnimationFrame(midden);
        }
    };
    midden();
    const kies = (e) => {
        const doel = e.target.closest('[data-kies]');
        if (doel) setTriggerValue('gekozen', doel.getAttribute('data-kies'));
    };
    vak.onclick = kies;
    vak.onkeydown = (e) => {
        if ((e.key === 'Enter' || e.key === ' ') && e.target.closest('[data-kies]')) {
            e.preventDefault();
            kies(e);
        }
    };
}
"""

_TEKENING = st.components.v2.component("verspaning_tekening", css=CSS, js=JS)


def klikbare_tekening(html, key):
    """Toont de tekening. Geeft bij een tik 'soort:waarde' terug (bijv. 'rek:VSA', 'loc:VSA-02-3'), anders None."""
    resultaat = _TEKENING(data=html, key=key, on_gekozen_change=lambda: None)
    return resultaat.gekozen
