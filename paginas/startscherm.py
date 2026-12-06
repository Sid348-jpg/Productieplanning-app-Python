"""
Dashboard: grote, klikbare knoppen met een tekening, voor de werkvloer.

Order starten / Order stoppen -> machinegroep -> machine -> Productieplanning
met alleen die machine. Voorraad, Onderhoud en Storing openen direct de pagina.
De cijfers die eerst op het Dashboard stonden, staan nu op de pagina Kengetallen.
"""

import html

import streamlit as st

from components.dashboard_iconen import GROEN, ROOD, icoon_img, machine_img
from utils.menu import pagina_kop
from utils.startscherm import GROEP_SOORT, groepen, machines_in_groep

# Waar je bent: actie (None = hoofdscherm, "starten" of "stoppen") en de gekozen groep
ACTIE = "dash_actie"
GROEP = "dash_groep"

ACTIES = {
    "starten": ("Order starten", GROEN),
    "stoppen": ("Order stoppen", ROOD),
}

# Hele kaart klikbaar: een onzichtbare knop ligt over de kaart (zoals bij Kengetallen)
st.html(
    f"""
    <style>
    [class*="st-key-dt_"] {{
        position: relative;
    }}
    [class*="st-key-dk_"] {{
        position: absolute !important;
        inset: 0 !important;
        z-index: 5;
        margin: 0 !important;
        width: 100% !important;
        height: 100% !important;
    }}
    [class*="st-key-dk_"] div,
    [class*="st-key-dk_"] button {{
        width: 100% !important;
        height: 100% !important;
        min-height: 0 !important;
    }}
    [class*="st-key-dk_"] button {{
        opacity: 0;
        cursor: pointer;
    }}
    .dg-knop {{
        border: 2px solid #ddd;
        border-radius: 16px;
        background: #fff;
        padding: 14px 10px 12px 10px;
        text-align: center;
        transition: border-color 0.15s, box-shadow 0.15s;
    }}
    [class*="st-key-dt_"]:hover .dg-knop {{
        border-color: {ROOD};
        box-shadow: 0 3px 10px rgba(0,0,0,0.15);
    }}
    [class*="st-key-dt_"]:active .dg-knop {{
        transform: scale(0.98);
    }}
    </style>
    """
)


def _kaart_html(titel, uitleg, tekening, kleur="#222"):
    return (
        f"<div class='dg-knop' style='border-color:{kleur}'>{tekening}"
        f"<div style='font-size:1.35rem; font-weight:700; color:{kleur}; margin-top:8px'>"
        f"{html.escape(titel)}</div>"
        f"<div style='font-size:0.9rem; color:#666'>{html.escape(uitleg)}</div></div>"
    )


def kaart(sleutel, titel, uitleg, tekening, kleur="#222", on_click=None, args=()):
    """Grote klikbare kaart met tekening. Geeft True terug als erop geklikt is."""
    with st.container(key=f"dt_{sleutel}"):
        st.html(_kaart_html(titel, uitleg, tekening, kleur))
        return st.button(titel, key=f"dk_{sleutel}", on_click=on_click, args=args)


def _kies_actie(actie):
    st.session_state[ACTIE] = actie
    st.session_state[GROEP] = None


def _kies_groep(letter):
    st.session_state[GROEP] = letter


def _terug():
    if st.session_state.get(GROEP):
        st.session_state[GROEP] = None
    else:
        st.session_state[ACTIE] = None


def _naar(pagina):
    """Naar een andere pagina; de volgende keer begint het Dashboard weer bovenaan."""
    st.session_state[ACTIE] = None
    st.session_state[GROEP] = None
    st.switch_page(pagina)


pagina_kop("paginas/startscherm.py")

actie = st.session_state.get(ACTIE)
groep = st.session_state.get(GROEP)

# ---------- Hoofdscherm ----------
if actie not in ACTIES:
    links, rechts = st.columns(2)
    with links:
        kaart("starten", "Order starten", "Kies machinegroep en machine",
              icoon_img("starten", 130), GROEN, on_click=_kies_actie, args=("starten",))
    with rechts:
        kaart("stoppen", "Order stoppen", "Kies machinegroep en machine",
              icoon_img("stoppen", 130), ROOD, on_click=_kies_actie, args=("stoppen",))

    knoppen = [
        ("voorraad", "Voorraad", "Voorraad per artikel", "paginas/voorraad.py"),
        ("onderhoud", "Onderhoud", "Wekelijks onderhoud", "paginas/onderhoud.py"),
        ("storing", "Storing", "Storingen en gepland onderhoud", "paginas/storingen.py"),
    ]
    for kolom, (sleutel, titel, uitleg, pagina) in zip(st.columns(3), knoppen):
        with kolom:
            if kaart(sleutel, titel, uitleg, icoon_img(sleutel, 100)):
                _naar(pagina)
    st.stop()

# ---------- Order starten / stoppen ----------
actie_titel, actie_kleur = ACTIES[actie]
alle_groepen = {letter: (keuze, naam) for letter, keuze, naam in groepen()}
lamp = actie_kleur

terug_kolom, kop_kolom = st.columns([1, 4], vertical_alignment="center")
terug_kolom.button("Terug", icon=":material/arrow_back:", on_click=_terug, width="stretch", key="dash_terug")
if groep in alle_groepen:
    kop_kolom.subheader(f"{actie_titel} · {alle_groepen[groep][1]} · kies de machine")
else:
    kop_kolom.subheader(f"{actie_titel} · kies de machinegroep")

if groep not in alle_groepen:
    # Stap 1: machinegroep
    lijst = list(alle_groepen.items())
    for start in range(0, len(lijst), 3):
        for kolom, (letter, (_keuze, naam)) in zip(st.columns(3), lijst[start:start + 3]):
            with kolom:
                aantal = len(machines_in_groep(letter))
                kaart(f"g_{letter}", naam, f"{aantal} machine{'s' if aantal != 1 else ''}",
                      machine_img(GROEP_SOORT[letter], lamp), on_click=_kies_groep, args=(letter,))
    st.stop()

# Stap 2: machine -> Productieplanning met alleen deze machine
keuze_groep = alle_groepen[groep][0]
machines = machines_in_groep(groep)
for start in range(0, len(machines), 4):
    for kolom, (i, (plaats, naam, soort)) in zip(
        st.columns(4), enumerate(machines[start:start + 4], start)
    ):
        with kolom:
            if kaart(f"m_{i}", naam, plaats, machine_img(soort, lamp)):
                st.session_state.planning_keuze = {
                    "groep": keuze_groep,
                    "plaats": plaats,
                    "machine": naam,
                    "actie": actie,
                }
                _naar("paginas/planning.py")
