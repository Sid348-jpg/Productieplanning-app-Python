# Orders volgen in de app: eigen gevolgde orders en eigen ntfy-kanaal (sql/2026-12-orders-volgen.sql).
import secrets

import streamlit as st

from utils.opslag import data_versie, nieuwe_versie
from utils.volg_melding import KANALEN, TABEL


def _email():
    return str(st.session_state.get("gebruiker") or "").lower()


# Kort onthouden: order_volgen.py op de pc haalt gerede orders zelf weg
@st.cache_data(ttl=60, show_spinner=False)
def _laad(versie, email):
    rijen = (st.session_state.supabase.table(TABEL)
             .select("bron, productienummer, artikelnummer").eq("email", email).execute().data or [])
    return {(r["bron"], r["productienummer"], r["artikelnummer"]) for r in rijen}


def laad_gevolgd(bron):
    """{(productienummer, artikelnummer)} die deze gebruiker volgt; None als volgen niet mag of de tabel niet te lezen is."""
    if not st.session_state.get("mag_volgen"):
        return None
    try:
        return {(p, a) for b, p, a in _laad(data_versie(), _email()) if b == bron}
    except Exception:  # tabel bestaat nog niet (SQL nog niet uitgevoerd)
        return None


def zet_volgen(bron, sleutel, aan):
    rij = {"email": _email(), "bron": bron, "productienummer": sleutel[0], "artikelnummer": sleutel[1]}
    tabel = st.session_state.supabase.table(TABEL)
    if aan:
        eigen_kanaal()  # zonder kanaal komt er geen melding
        tabel.upsert(rij, on_conflict="email,bron,productienummer,artikelnummer").execute()
    else:
        vraag = tabel.delete()
        for veld, waarde in rij.items():
            vraag = vraag.eq(veld, waarde)
        vraag.execute()
    nieuwe_versie()


@st.cache_data(ttl=900, show_spinner=False)
def _kanaal(email):
    tabel = st.session_state.supabase.table(KANALEN)
    rijen = tabel.select("kanaal").eq("email", email).execute().data
    if rijen:
        return rijen[0]["kanaal"]
    kanaal = f"degier-volg-{secrets.token_hex(10)}"
    st.session_state.supabase.table(KANALEN).insert({"email": email, "kanaal": kanaal}).execute()
    return kanaal


def eigen_kanaal():
    """De eigen ntfy-kanaalnaam; wordt de eerste keer gemaakt."""
    return _kanaal(_email())
