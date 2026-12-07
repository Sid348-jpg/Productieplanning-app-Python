"""
Voorbeeld voor de assemblage-app: kopieer dit naar paginas/dashboard.py en pas de lijsten aan.
De namen, stations en pagina's hieronder zijn verzonnen voorbeelden.
"""

import streamlit as st

from dashboard_kit.dashboard import toon_dashboard
from dashboard_kit.iconen import GROEN, ROOD

st.title("Dashboard")

ACTIES = [
    {"sleutel": "starten", "titel": "Order starten", "uitleg": "Kies lijn en station",
     "kleur": GROEN, "icoon": "starten"},
    {"sleutel": "stoppen", "titel": "Order stoppen", "uitleg": "Kies lijn en station",
     "kleur": ROOD, "icoon": "stoppen"},
]

# Tekeningen die er al zijn: werkbank, testbank, verpakken, draaien, frezen, zagen, wassen, ...
LIJNEN = [
    {"sleutel": "A", "naam": "Montage", "soort": "werkbank", "items": [
        {"code": "MON01", "naam": "Montage 1", "soort": "werkbank"},
        {"code": "MON02", "naam": "Montage 2", "soort": "werkbank"},
    ]},
    {"sleutel": "B", "naam": "Testen", "soort": "testbank", "items": [
        {"code": "TST01", "naam": "Testbank 1", "soort": "testbank"},
    ]},
    {"sleutel": "C", "naam": "Verpakken", "soort": "verpakken", "items": [
        {"code": "VER01", "naam": "Verpakstation", "soort": "verpakken"},
    ]},
]

MENU = [
    {"sleutel": "voorraad", "titel": "Voorraad", "uitleg": "Voorraad per artikel",
     "pagina": "voorraad", "icoon": "voorraad"},
    {"sleutel": "onderhoud", "titel": "Onderhoud", "uitleg": "Wekelijks onderhoud",
     "pagina": "onderhoud", "icoon": "onderhoud"},
    {"sleutel": "storing", "titel": "Storing", "uitleg": "Storingen en gepland onderhoud",
     "pagina": "storingen", "icoon": "storing"},
]


def bij_keuze(actie, lijn, station):
    """Een station is gekozen: onthoud de keuze en open de planning."""
    st.session_state.planning_keuze = {
        "lijn": lijn["naam"], "station": station["code"], "actie": actie,
    }
    st.switch_page("paginas/planning.py")


toon_dashboard(ACTIES, LIJNEN, MENU, bij_keuze,
               woorden={"groep": "lijn", "item": "station", "items": "stations"})
