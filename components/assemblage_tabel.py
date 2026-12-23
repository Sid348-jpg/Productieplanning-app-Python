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
.vink { width: 44px; min-width: 44px; padding: 0; text-align: center; }
.vink label { display: flex; align-items: center; justify-content: center; height: 34px; }
.vink input { width: 20px; height: 20px; margin: 0; accent-color: #D0323A; }
.getal { text-align: right; }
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
    vak.onchange = (e) => {
        const v = e.target.dataset;
        if (v.rij === undefined) return;
        setTriggerValue('vink', [Number(v.rij), v.status, e.target.checked]);
    };
}
"""

_TABEL = st.components.v2.component("assemblage_tabel", css=CSS, js=JS)


def assemblage_tabel(html, teller, key, bij_vink):
    """teller: verandert na elk vinkje, zodat de tabel ook na een mislukte opslag klopt."""
    _TABEL(data={"html": html, "teller": teller}, key=key, on_vink_change=bij_vink)
