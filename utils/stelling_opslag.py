"""
Bundels materiaal in de stellingen van de verspaning: ophalen en opslaan in Supabase.

Tabel verspaning_bundels (sql/2026-12-verspaning-bundels.sql): per plek kunnen meerdere
bundels liggen. Per bundel: soort materiaal, diameter (mm), lengte (mm), aantal staven,
PO-nummer en artikelnummer (beide niet verplicht).
Toegang volgens de Row Level Security: iedereen leest, alleen de beheerder schrijft.
"""

import datetime as dt

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie

TABEL = "verspaning_bundels"
KOLOMMEN = "id, locatie, materiaalsoort, diameter, lengte, aantal, po_nummer, artikelnummer"


class GeenToegang(Exception):
    """De tabel bestaat (nog) niet of kon niet worden gelezen."""


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _bundels(versie):
    try:
        antwoord = st.session_state.supabase.table(TABEL).select(KOLOMMEN).order("id").execute()
    except Exception as fout:  # niet onthouden: de volgende keer opnieuw proberen
        raise GeenToegang(str(fout)) from fout
    return antwoord.data or []


def bundels_per_locatie(omschrijvingen):
    """
    Woordenboek locatie -> lijst bundels (oudste eerst), met de omschrijving van het artikel erbij.
    Geeft None als de tabel niet gelezen kon worden.
    """
    try:
        rijen = _bundels(data_versie())
    except GeenToegang:
        return None
    per_locatie = {}
    for r in rijen:
        bundel = {**r, "omschrijving": omschrijvingen.get(r.get("artikelnummer") or "", "")}
        per_locatie.setdefault(r["locatie"], []).append(bundel)
    return per_locatie


def voeg_bundel_toe(locatie, materiaalsoort, diameter, lengte, aantal, po_nummer="", artikelnummer=""):
    """Legt een extra bundel op een plek (wat er al lag blijft liggen)."""
    st.session_state.supabase.table(TABEL).insert(
        {
            "locatie": locatie,
            "materiaalsoort": materiaalsoort.strip(),
            "diameter": diameter,
            "lengte": lengte,
            "aantal": aantal,
            "po_nummer": (po_nummer or "").strip(),
            "artikelnummer": artikelnummer or "",
            "geplaatst_door": st.session_state.gebruiker,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
    ).execute()
    nieuwe_versie()


def haal_bundel_weg(bundel_id):
    st.session_state.supabase.table(TABEL).delete().eq("id", bundel_id).execute()
    nieuwe_versie()
