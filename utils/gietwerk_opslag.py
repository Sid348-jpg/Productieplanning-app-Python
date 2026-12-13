"""
Ruw gietwerk op de plattegrond verspaning: hoeveel pallets er naast elkaar staan, in Supabase
(tabel ruw_gietwerk_instelling, één rij; sql/2026-12-ruw-gietwerk.sql). De pallets zelf staan
in verspaning_dragers, net als de andere palletplekken.
Toegang volgens de Row Level Security: iedereen leest; opslaan alleen de beheerder en
gebruikers met het vinkje mag_plaatsen.
"""

import datetime as dt

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie
from utils.ruw_gietwerk import BREED_STANDAARD, schoon_breed

INSTELLING = "ruw_gietwerk_instelling"


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _breed(versie):
    rijen = st.session_state.supabase.table(INSTELLING).select("breed").eq("id", 1).execute().data or []
    return schoon_breed(rijen[0]["breed"]) if rijen else BREED_STANDAARD


def breed():
    """Pallets naast elkaar; standaard als de tabel (nog) niet te lezen is."""
    try:
        return _breed(data_versie())
    except Exception:
        return BREED_STANDAARD


def zet_breed(aantal):
    st.session_state.supabase.table(INSTELLING).upsert(
        {"id": 1, "breed": schoon_breed(aantal), "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat()},
        on_conflict="id",
    ).execute()
    nieuwe_versie()
