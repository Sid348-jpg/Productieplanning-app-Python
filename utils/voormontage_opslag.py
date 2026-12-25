# Opslag van de voormontage in Supabase (sql/2026-12-voormontage.sql).
import datetime as dt

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie
from utils.voormontage import WEKEN_HISTORIE

PRODUCTEN, MUTATIES, VOORRAAD = "voormontage_producten", "voormontage_mutaties", "voormontage_voorraad"


def _tabel(naam):
    return st.session_state.supabase.table(naam)


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _laad_voorraad(versie):
    return _tabel(VOORRAAD).select("*").order("artikelnummer").execute().data or []


def laad_voorraad():
    """Alle artikelen met hun voorraad; None als de tabel niet te lezen is."""
    try:
        return _laad_voorraad(data_versie())
    except Exception:  # tabel bestaat nog niet (SQL nog niet uitgevoerd)
        return None


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _laad_mutaties(versie, vanaf):
    return (_tabel(MUTATIES).select("artikelnummer, aantal, soort, productiedatum, door, op")
            .gte("op", vanaf).order("op", desc=True).limit(1000).execute().data or [])


def laad_mutaties():
    """Boekingen van de laatste weken, nieuwste eerst."""
    vanaf = (dt.date.today() - dt.timedelta(weeks=WEKEN_HISTORIE)).isoformat()
    return _laad_mutaties(data_versie(), vanaf)


def actueel(artikelnummer):
    """Het artikel met de voorraad van dit moment (niet uit het geheugen)."""
    rijen = _tabel(VOORRAAD).select("*").eq("artikelnummer", artikelnummer).execute().data
    return rijen[0] if rijen else None


def boek(artikelnummer, aantal, soort, productiedatum=None):
    _tabel(MUTATIES).insert({
        "artikelnummer": artikelnummer,
        "aantal": int(aantal),
        "soort": soort,
        "productiedatum": productiedatum.isoformat() if productiedatum else None,
        "door": st.session_state.get("gebruiker"),
        "op": dt.datetime.now(dt.timezone.utc).isoformat(),
    }).execute()
    nieuwe_versie()


def voeg_artikel_toe(artikelnummer, omschrijving, minimum, melding):
    _tabel(PRODUCTEN).insert({
        "artikelnummer": artikelnummer, "omschrijving": omschrijving,
        "minimum": int(minimum), "melding": bool(melding), "actief": True,
    }).execute()
    nieuwe_versie()


def wijzig_artikel(artikelnummer, velden):
    _tabel(PRODUCTEN).update(velden).eq("artikelnummer", artikelnummer).execute()
    nieuwe_versie()
