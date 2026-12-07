# De herbruikbare Dashboard-kit (Export/dashboard_kit) geeft dezelfde pagina als het echte Dashboard.
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

MAP = Path(__file__).resolve().parent.parent
PAGINA = str(MAP / "paginas" / "startscherm.py")
sys.path.insert(0, str(MAP / "Export"))  # zoals de kit in een andere app staat


def _kit_pagina():
    from dashboard_kit.dashboard import toon_dashboard
    from dashboard_kit.iconen import GROEN, ROOD
    from utils.startscherm import GROEP_SOORT, groepen, machines_in_groep

    acties = [
        {"sleutel": "starten", "titel": "Order starten", "uitleg": "Kies machinegroep en machine",
         "kleur": GROEN, "icoon": "starten"},
        {"sleutel": "stoppen", "titel": "Order stoppen", "uitleg": "Kies machinegroep en machine",
         "kleur": ROOD, "icoon": "stoppen"},
    ]
    gr = [
        {"sleutel": letter, "naam": naam, "soort": GROEP_SOORT[letter],
         "items": [{"code": p, "naam": m, "soort": s} for p, m, s in machines_in_groep(letter)]}
        for letter, _k, naam in groepen()
    ]
    menu = [
        {"sleutel": "voorraad", "titel": "Voorraad", "uitleg": "Voorraad per artikel",
         "pagina": "voorraad", "icoon": "voorraad"},
        {"sleutel": "onderhoud", "titel": "Onderhoud", "uitleg": "Wekelijks onderhoud",
         "pagina": "onderhoud", "icoon": "onderhoud"},
        {"sleutel": "storing", "titel": "Storing", "uitleg": "Storingen en gepland onderhoud",
         "pagina": "storingen", "icoon": "storing"},
    ]
    toon_dashboard(acties, gr, menu, lambda actie, groep, item: None,
                   woorden={"groep": "machinegroep", "item": "machine", "items": "machines"})



def _html(at):
    return [h.proto.body for h in at.get("html")]


def test_kit_geeft_dezelfde_pagina_als_het_echte_dashboard():
    echt = AppTest.from_file(PAGINA, default_timeout=30).run()
    assert not echt.exception
    kit = AppTest.from_function(_kit_pagina, default_timeout=30).run()
    assert not kit.exception, kit.exception
    # Het eerste blok van het echte Dashboard is de paginakop; die hoort bij de app, niet bij de kit
    assert _html(echt)[1:] == _html(kit)
    assert [k.key for k in echt.button] == [k.key for k in kit.button]
