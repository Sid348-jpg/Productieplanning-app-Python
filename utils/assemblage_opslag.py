# De vinkjes van de assemblageplanning in Supabase (sql/2026-12-assemblage-vinkjes.sql).
import datetime as dt

import streamlit as st

from utils.alle_regels import alle_regels
from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie

TABEL = "assemblage_status"


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _laad(versie):
    supabase = st.session_state.supabase
    rijen = alle_regels(
        lambda: supabase.table(TABEL).select("productienummer, artikelnummer, status"),
        ("productienummer", "artikelnummer"),
    )
    return {(r["productienummer"], r["artikelnummer"]): r["status"] for r in rijen}


def laad_status():
    """{(productienummer, artikelnummer): status}; None als de tabel niet te lezen is."""
    try:
        return _laad(data_versie())
    except Exception:  # tabel bestaat nog niet (SQL nog niet uitgevoerd)
        return None


def bewaar_status(sleutel, status):
    """status None = vinkje weg."""
    productienummer, artikelnummer = sleutel
    tabel = st.session_state.supabase.table(TABEL)
    if status is None:
        tabel.delete().eq("productienummer", productienummer).eq("artikelnummer", artikelnummer).execute()
    else:
        tabel.upsert(
            {
                "productienummer": productienummer,
                "artikelnummer": artikelnummer,
                "status": status,
                "door": st.session_state.get("gebruiker"),
                "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
            },
            on_conflict="productienummer,artikelnummer",
        ).execute()
    nieuwe_versie()
