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
