"""
Materiaal in de stellingen van de verspaning: ophalen en opslaan in Supabase.

Gedeeld met de logistiek-app: tabel logistiek_bakken (locatie, artikelnummer, aantal,
geplaatst_door, bijgewerkt) plus de bundelgegevens materiaalsoort, diameter (mm) en lengte (mm)
(sql/2026-12-stellingen-bundels.sql). Aantal = aantal staven in de bundel. Toegang volgens de Row Level Security van die app
(nu alleen de beheerder).
"""

import datetime as dt

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie
from utils.stelling_indeling import alle_locaties

TABEL = "logistiek_bakken"


class GeenToegang(Exception):
    """De tabel bestaat (nog) niet of kon niet worden gelezen."""


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _bakken(versie, locaties):
    try:
        antwoord = (
            st.session_state.supabase.table(TABEL)
            .select("locatie, artikelnummer, aantal, materiaalsoort, diameter, lengte")
            .in_("locatie", list(locaties))
            .execute()
        )
    except Exception as fout:  # niet onthouden: de volgende keer opnieuw proberen
        raise GeenToegang(str(fout)) from fout
    return antwoord.data or []


def bakken_per_locatie(omschrijvingen):
    """
    Woordenboek locatie -> bak (alleen de stellingen van de verspaning), met de omschrijving
    van het artikel erbij. Geeft None als de tabel niet gelezen kon worden.
    """
    try:
        rijen = _bakken(data_versie(), tuple(alle_locaties()))
    except GeenToegang:
        return None
    return {
        r["locatie"]: {**r, "omschrijving": omschrijvingen.get(r.get("artikelnummer") or "", "")}
        for r in rijen
    }


def bewaar_bak(locatie, materiaalsoort, diameter, lengte, aantal, artikelnummer=""):
    """Legt een bundel op een locatie (wat er al lag wordt vervangen). Artikelnummer is niet verplicht."""
    st.session_state.supabase.table(TABEL).upsert(
        {
            "locatie": locatie,
            "artikelnummer": artikelnummer or "",
            "materiaalsoort": materiaalsoort.strip(),
            "diameter": diameter,
            "lengte": lengte,
            "aantal": aantal,
            "geplaatst_door": st.session_state.gebruiker,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        },
        on_conflict="locatie",
    ).execute()
    nieuwe_versie()


def haal_bak_weg(locatie):
    st.session_state.supabase.table(TABEL).delete().eq("locatie", locatie).execute()
    nieuwe_versie()
