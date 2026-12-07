"""
Opslag voor de gereedschapskosten per order (Supabase).

Tabellen: gereedschap_artikelen, gereedschap_boekingen, gereedschap_prijzen
          (aanmaken met sql/2026-12-gereedschap-kosten.sql).
Prijzen zijn finance-gegevens: de database laat alleen de afgesproken adressen ze lezen.
"""

import datetime as dt

import streamlit as st

from utils.gereedschap_opslag import huidige_email


def _sb():
    return st.session_state.supabase


@st.cache_data(ttl=120, show_spinner=False)
def laad_artikelen():
    """Alle gereedschap (code, omschrijving), op code."""
    antwoord = _sb().table("gereedschap_artikelen").select("code, omschrijving").order("code").execute()
    return antwoord.data or []


@st.cache_data(ttl=120, show_spinner=False)
def laad_boekingen():
    """Alle boekingen, nieuwste eerst."""
    antwoord = (
        _sb().table("gereedschap_boekingen").select("*").order("geboekt_op", desc=True).execute()
    )
    return antwoord.data or []


@st.cache_data(ttl=120, show_spinner=False)
def laad_prijzen():
    """Prijzen per stuk; alleen te lezen voor de afgesproken adressen."""
    return _sb().table("gereedschap_prijzen").select("code, prijs").execute().data or []


def wis_cache():
    laad_artikelen.clear()
    laad_boekingen.clear()
    laad_prijzen.clear()


def voeg_artikel_toe(code, omschrijving):
    """Nieuw gereedschap in de lijst (mag iedereen)."""
    _sb().table("gereedschap_artikelen").insert({
        "code": code.strip(),
        "omschrijving": (omschrijving or "").strip() or None,
        "ingevoerd_door": huidige_email(),
    }).execute()
    wis_cache()


def boek(ordernummer, artikelnummer, code, aantal):
    """Gereedschap boeken op een order, onder het adres van de ingelogde gebruiker."""
    _sb().table("gereedschap_boekingen").insert({
        "ordernummer": str(ordernummer).strip(),
        "artikelnummer": (str(artikelnummer).strip() or None) if artikelnummer else None,
        "code": code,
        "aantal": aantal,
        "geboekt_door": huidige_email(),
    }).execute()
    laad_boekingen.clear()


def verwijder_boeking(boeking_id):
    _sb().table("gereedschap_boekingen").delete().eq("id", boeking_id).execute()
    laad_boekingen.clear()


def bewaar_prijzen(prijzen):
    """{code: prijs}; lege prijzen worden verwijderd. Alleen de beheerder (database)."""
    nu = dt.datetime.now(dt.timezone.utc).isoformat()
    for code, prijs in prijzen.items():
        if prijs is None:
            _sb().table("gereedschap_prijzen").delete().eq("code", code).execute()
        else:
            _sb().table("gereedschap_prijzen").upsert(
                {"code": code, "prijs": float(prijs), "bijgewerkt": nu}, on_conflict="code"
            ).execute()
    laad_prijzen.clear()
