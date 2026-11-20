import datetime as dt

import streamlit as st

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