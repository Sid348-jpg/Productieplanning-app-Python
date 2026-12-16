"""
Klikbare tekening: toont HTML uit utils/stelling_tekening.py en geeft door waar op getikt is.
Zelfde onderdeel als in de logistiek-app (utils/klikbaar.py).
"""

import streamlit as st

from utils.stelling_tekening import CSS

# De HTML komt alleen uit utils/stelling_tekening.py; teksten uit de database zijn daar
# met escape() onschadelijk gemaakt.
JS = """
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
