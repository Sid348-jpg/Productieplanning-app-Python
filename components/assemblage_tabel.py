"""
Vaste tabel van de assemblageplanning: kolommen niet te verslepen, verbreden of sorteren,
de kopregel blijft bovenaan staan. De HTML komt uit utils/assemblage.py (tabel_html).
"""

import streamlit as st

CSS = """
.vak { overflow: auto; max-height: min(640px, 70vh); border: 1px solid #dddddd; border-radius: 8px;
    background: #fff; }
table { border-collapse: separate; border-spacing: 0; min-width: 100%; font-family: var(--st-font);
    font-size: 14px; color: #212121; }
th, td { padding: 0 10px; height: 34px; white-space: nowrap; text-align: left;
    border-right: 1px solid #e6e7ea; border-bottom: 1px solid #e6e7ea; }
th { position: sticky; top: 0; z-index: 1; background: #f4f5f7; font-weight: 600; }
/* Vinkjes: smal, en ze blijven links staan bij opzij schuiven */
.vink { width: 44px; min-width: 44px; max-width: 44px; padding: 0; text-align: center; position: sticky; left: 0; }
.vink:nth-child(2) { left: 45px; }
.vink:nth-child(3) { left: 90px; }
.vink:nth-child(4) { left: 135px; }
th.vink { z-index: 2; font-size: 12px; }
td.vink { z-index: 1; background: inherit; }
tbody tr { background: #fff; }
.vink label { display: flex; align-items: center; justify-content: center; height: 34px; }
.vink input { width: 20px; height: 20px; margin: 0; accent-color: #D0323A; }
.artikel { border: 0; background: none; padding: 0; height: 34px; font: inherit; color: inherit;
    text-decoration: underline; cursor: pointer; }
.getal { text-align: right; }
/* Planning GW: smalle aantalvakjes; extra ruimte gaat naar de tekstkolommen */
.smal .getal { width: 1%; padding: 0 4px; font-size: 13px; line-height: 1.2; text-align: center; }
.totaal td { font-weight: 700; }
"""

JS = """
export default function(component) {
    const { data, setTriggerValue, parentElement } = component;
    let vak = parentElement.querySelector('.vak');
    if (!vak) {
        vak = document.createElement('div');
        vak.className = 'vak';
        parentElement.appendChild(vak);
    }
    // Alleen opnieuw tekenen als er iets veranderd is; de schuifstand blijft staan.
    if (vak._getekend !== data.html + data.teller) {
        const boven = vak.scrollTop, links = vak.scrollLeft;
        vak.innerHTML = data.html;
        vak._getekend = data.html + data.teller;
        vak.scrollTop = boven;
        vak.scrollLeft = links;
    }
    vak.onclick = (e) => {
        const a = e.target.dataset.artikel;
        if (a !== undefined) setTriggerValue('artikel', Number(a));
    };
    vak.onchange = (e) => {
        const v = e.target.dataset;
        if (v.rij === undefined) return;
        setTriggerValue('vink', [Number(v.rij), v.status, e.target.checked]);
    };
}
"""

_TABEL = st.components.v2.component("assemblage_tabel", css=CSS, js=JS)


def assemblage_tabel(html, teller, key, bij_vink, bij_artikel):
    """teller: verandert na elk vinkje, zodat de tabel ook na een mislukte opslag klopt."""
    _TABEL(data={"html": html, "teller": teller}, key=key, on_vink_change=bij_vink,
           on_artikel_change=bij_artikel)
