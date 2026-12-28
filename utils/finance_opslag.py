# Ophalen en bewaren voor de Finance-pagina's.
# - Tabel "finance_gegevens": tarieven, personeel en het voorraadrapport.
#   Aanmaken met sql/finance_gegevens.sql (alleen de afgesproken e-mailadressen).
# - De Finance-pagina's lezen de andere tabellen alleen; ze schrijven er nooit in.
import datetime as dt

import streamlit as st

from utils.alle_regels import alle_regels
from utils.opslag import laad_gegevens

FINANCE_TABEL = "finance_gegevens"


class _GeenGegevens(Exception):
    """Wordt gebruikt zodat een leeg antwoord NIET in de cache komt."""


@st.cache_data(ttl=300, show_spinner=False)
def _laad(tabel, naam):  # alleen voor finance_gegevens
    supabase = st.session_state.supabase
    antwoord = (
        supabase.table(tabel).select("data, bijgewerkt").eq("naam", naam).execute()
    )
    if not antwoord.data:
        raise _GeenGegevens()
    return antwoord.data[0]["data"], antwoord.data[0]["bijgewerkt"]


def laad_finance(naam):
    """
    Gegevens van deze app. Geeft (data, bijgewerkt, foutmelding).
    Foutmelding is gevuld als de tabel nog niet bestaat of niet te lezen is.
    """
    try:
        data, bijgewerkt = _laad(FINANCE_TABEL, naam)
        return data, bijgewerkt, None
    except _GeenGegevens:
        return None, None, None
    except Exception as fout:
        return None, None, str(fout)


def laad_planning(naam):
    """Imports van de Productieplanning (bijv. 'voorraad', 'geproduceerd'). Alleen lezen."""
    try:
        return laad_gegevens(naam)
    except Exception:
        return None, None


def bewaar_finance(naam, data):
    """Bewaart gegevens van deze app; de oude versie met dezelfde naam wordt vervangen."""
    supabase = st.session_state.supabase
    supabase.table(FINANCE_TABEL).upsert(
        {
            "naam": naam,
            "data": data,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        },
        on_conflict="naam",
    ).execute()
    _laad.clear()


def datum_tekst(bijgewerkt):
    """'2026-12-01T10:00:00+00:00' -> '01-12-2026 11:00' (Nederlandse tijd)."""
    try:
        import pandas as pd

        return pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam").strftime("%d-%m-%Y %H:%M")
    except Exception:
        return ""


@st.cache_data(ttl=300, show_spinner=False)
def _laad_tabel(tabel):
    supabase = st.session_state.supabase
    return alle_regels(lambda: supabase.table(tabel).select("*"))


def laad_tabel(tabel):
    """
    Een hele tabel (bijv. 'storingen'). Alleen lezen.
    Geeft (rijen, foutmelding); foutmelding is gevuld als de tabel niet te lezen is.
    """
    try:
        return _laad_tabel(tabel), None
    except Exception as fout:
        return [], str(fout)
