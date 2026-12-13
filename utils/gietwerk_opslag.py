"""
Pallets ruw gietwerk op de plattegrond verspaning: ophalen en opslaan in Supabase
(sql/2026-12-ruw-gietwerk.sql).

- ruw_gietwerk_pallets: per plek (RG-kolom-rij) één artikelnummer (begint met E.R).
- ruw_gietwerk_instelling: één rij met het aantal pallets naast elkaar.
Toegang volgens de Row Level Security: iedereen leest; opslaan alleen de beheerder en
gebruikers met het vinkje mag_gietwerk (gebruikers_toegang).
"""

import datetime as dt

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie
from utils.ruw_gietwerk import BREED_STANDAARD, schoon_breed

PALLETS = "ruw_gietwerk_pallets"
INSTELLING = "ruw_gietwerk_instelling"


class GeenToegang(Exception):
    """De tabel bestaat (nog) niet of kon niet worden gelezen."""


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _laad(versie):
    try:
        supabase = st.session_state.supabase
        pallets = supabase.table(PALLETS).select("plek, artikelnummer").execute().data or []
        instelling = supabase.table(INSTELLING).select("breed").eq("id", 1).execute().data or []
    except Exception as fout:  # niet onthouden: de volgende keer opnieuw proberen
        raise GeenToegang(str(fout)) from fout
    breed = schoon_breed(instelling[0]["breed"]) if instelling else BREED_STANDAARD
    return {r["plek"]: r for r in pallets}, breed


def pallets_en_breed():
    """(woordenboek plek -> pallet, aantal naast elkaar); (None, standaard) als de tabellen niet te lezen zijn."""
    try:
        return _laad(data_versie())
    except GeenToegang:
        return None, BREED_STANDAARD


def zet_pallet(plek, artikelnummer):
    """Zet een pallet met dit artikel op de plek (vervangt wat er stond)."""
    st.session_state.supabase.table(PALLETS).upsert(
        {
            "plek": plek,
            "artikelnummer": artikelnummer.strip(),
            "geplaatst_door": st.session_state.gebruiker,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        },
        on_conflict="plek",
    ).execute()
    nieuwe_versie()


def haal_pallet_weg(plek):
    st.session_state.supabase.table(PALLETS).delete().eq("plek", plek).execute()
    nieuwe_versie()


def zet_breed(breed):
    st.session_state.supabase.table(INSTELLING).upsert(
        {"id": 1, "breed": schoon_breed(breed), "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat()},
        on_conflict="id",
    ).execute()
    nieuwe_versie()
