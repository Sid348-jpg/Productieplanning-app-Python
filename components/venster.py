"""
Vensters (st.dialog) open houden.

Een venster dat alleen bij één klik wordt getekend, verdwijnt zodra de pagina
helemaal opnieuw laadt (bijv. na het kiezen van een foto of meetrapport op een
telefoon). Daarom onthouden we hier welk venster open is; de pagina tekent het
dan bij elke keer laden opnieuw, tot Opslaan, Annuleren of het kruisje.

Er is altijd hooguit één venster open: een nieuw venster openen vervangt het oude.
"""

import streamlit as st

_SLEUTEL = "open_venster"

# Vensters die ook vanaf het Dashboard (plattegrond) geopend worden, met de machine al gekozen
STILSTAND_MELDEN = "stilstand_melden"  # paginas/storingen.py
AFVINKLIJST = "onderhoud_afvinklijst"  # paginas/onderhoud.py


def open_venster(naam, **gegevens):
    """Venster openen (of vervangen) met de gegevens die het nodig heeft."""
    st.session_state[_SLEUTEL] = {"naam": naam, "gegevens": gegevens}


def sluit_venster():
    """Venster dicht: niet meer opnieuw tekenen bij het laden van de pagina."""
    st.session_state.pop(_SLEUTEL, None)


def is_open(naam):
    venster = st.session_state.get(_SLEUTEL)
    return bool(venster) and venster["naam"] == naam


def venster_van_pagina(namen):
    """
    Het open venster als (naam, gegevens) als het bij deze pagina hoort, anders None.
    Een venster van een andere pagina wordt gesloten (anders komt het later
    onverwacht terug).
    """
    venster = st.session_state.get(_SLEUTEL)
    if not venster:
        return None
    if venster["naam"] not in namen:
        sluit_venster()
        return None
    return venster["naam"], venster["gegevens"]


# ---------- Paneel in de pagina (telefoon en tablet) ----------
# Een zwevend venster (st.dialog) valt op Streamlit Cloud op iPhone en iPad half weg: de app draait
# daar in een kader dat net zo hoog is als de hele pagina. Op aanraakschermen tonen we dezelfde
# inhoud daarom als gewoon paneel bovenaan de pagina (geen vaste positie, dus niets dat wegvalt).

_SCROLL = "paneel_gescrold"


def op_aanraakscherm():
    """Telefoon of tablet, aan de browser te zien. Een iPad die zich als Mac meldt krijgt het gewone venster."""
    try:
        agent = (st.context.headers.get("User-Agent") or "").lower()
    except Exception:
        return False
    return any(woord in agent for woord in ("iphone", "ipad", "ipod", "android", "mobile"))


def maak_paneelvak():
    """Lege plek bovenaan de pagina (neemt geen ruimte in) waar het paneel in komt."""
    return st.container()


def toon_venster(vak, titel, functie, *args, width="medium"):
    """
    De inhoud (functie) als venster op een pc, als paneel in `vak` op telefoon en tablet.
    De pagina scrolt eenmaal naar het paneel als het opent; Sluiten of een opgeslagen
    wijziging (sluit_venster) laat het weer verdwijnen.
    """
    if not op_aanraakscherm():
        st.dialog(titel, width=width, on_dismiss=sluit_venster)(functie)(*args)
        return
    handtekening = repr((titel, args))
    eerste_keer = st.session_state.get(_SCROLL) != handtekening
    st.session_state[_SCROLL] = handtekening
    with vak:
        if eerste_keer:
            st.html(
                """
                <script>
                setTimeout(function () {
                    var p = document.querySelector('.st-key-venster_paneel');
                    if (p) p.scrollIntoView({ block: 'start' });
                }, 200);
                </script>
                """,
                unsafe_allow_javascript=True,
            )
        st.html("<style>.st-key-venster_paneel { scroll-margin-top: 4.5rem; }</style>")

        @st.fragment
        def paneel():
            with st.container(border=True, key="venster_paneel"):
                kop, kruis = st.columns([5, 1], vertical_alignment="center")
                kop.markdown(f"#### {titel}")
                if kruis.button("", icon=":material/close:", key="venster_paneel_sluiten", help="Sluiten"):
                    sluit_venster()
                    st.rerun()
                functie(*args)

        paneel()


def paneel_gesloten():
    """Aanroepen als er geen venster open is: de volgende keer weer naar het paneel scrollen."""
    st.session_state.pop(_SCROLL, None)
