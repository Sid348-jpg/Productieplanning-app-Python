import datetime as dt
from zoneinfo import ZoneInfo

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie

STUK = 500  # zoveel orders per keer opslaan


def aantal_orders():
    """Hoeveel orders staan er in de tabel orderhistorie."""
    supabase = st.session_state.supabase
    antwoord = (
        supabase.table("orderhistorie")
        .select("productienummer", count="exact")
        .limit(1)
        .execute()
    )
    return antwoord.count or 0


def bewaar_orderhistorie(orders, voortgang=None):
    """
    Orders opslaan in de tabel orderhistorie: bekende bijwerken, nieuwe toevoegen.
    voortgang = functie die een getal tussen 0 en 1 krijgt (voor de voortgangsbalk).
    """
    supabase = st.session_state.supabase
    nu = dt.datetime.now(dt.timezone.utc).isoformat()

    # Dubbele productienummers in hetzelfde bestand: de laatste telt
    per_nummer = {}
    for o in orders:
        per_nummer[o["productienummer"]] = {
            "productienummer": o["productienummer"],
            "artikelnummer": o["artikelnummer"],
            "omschrijving": o["omschrijving"],
            "status": o["status"],
            "inproductiedatum": o["inproductiedatum"] or None,
            "productie_gereed": o["productie_gereed"] or None,
            "leverdatum": o["leverdatum"] or None,
            "seriegrootte": o["seriegrootte"],
            "bestelhoeveelheid": o["bestelhoeveelheid"],
            "geproduceerd": o["geproduceerd"],
            "geproduceerd_ja": o["geproduceerd_ja"],
            "bijgewerkt": nu,
        }
    regels = list(per_nummer.values())

    for begin in range(0, len(regels), STUK):
        supabase.table("orderhistorie").upsert(
            regels[begin:begin + STUK], on_conflict="productienummer"
        ).execute()
        if voortgang:
            voortgang(min(1.0, (begin + STUK) / len(regels)))
    return len(regels)


def orders_van_artikel(artikelnummer):
    """Alle orders van één artikel uit de orderhistorie."""
    supabase = st.session_state.supabase
    return (
        supabase.table("orderhistorie")
        .select("*")
        .eq("artikelnummer", str(artikelnummer).strip())
        .execute()
        .data
        or []
    )

@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _geproduceerd_in_jaar(jaar, versie):
    """Artikelnummers die in 'jaar' geproduceerd zijn (zelfde telling als het artikelvenster:
    geproduceerd_ja en het jaar van Productie gereed). Alleen de nodige kolommen, in stukken."""
    supabase = st.session_state.supabase
    artikelen = set()
    van = 0
    stap = 1000
    while True:
        data = (
            supabase.table("orderhistorie")
            .select("productienummer, artikelnummer, productie_gereed, geproduceerd_ja")
            .order("productienummer")
            .range(van, van + stap - 1)
            .execute()
            .data
            or []
        )
        for rij in data:
            if rij.get("geproduceerd_ja") and str(rij.get("productie_gereed") or "").startswith(str(jaar)):
                artikelen.add(str(rij.get("artikelnummer") or "").strip())
        if len(data) < stap:
            break
        van += stap
    return artikelen


def artikelen_geproduceerd_dit_jaar():
    """Artikelnummers die dit jaar geproduceerd zijn (15 minuten onthouden)."""
    jaar = dt.datetime.now(ZoneInfo("Europe/Amsterdam")).year
    return _geproduceerd_in_jaar(jaar, data_versie())


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _afgeronde_orders(versie):
    supabase = st.session_state.supabase
    orders = []
    van = 0
    stap = 1000
    while True:
        data = (
            supabase.table("orderhistorie")
            .select("productienummer, artikelnummer, omschrijving, geproduceerd, productie_gereed")
            .eq("geproduceerd_ja", True)
            .order("productienummer")
            .range(van, van + stap - 1)
            .execute()
            .data
            or []
        )
        orders.extend(data)
        if len(data) < stap:
            break
        van += stap
    return orders


def afgeronde_orders():
    """Afgeronde, geproduceerde orders uit de orderhistorie (alleen de nodige kolommen,
    15 minuten onthouden)."""
    return _afgeronde_orders(data_versie())
