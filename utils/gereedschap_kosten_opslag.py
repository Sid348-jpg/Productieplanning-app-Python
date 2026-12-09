"""
Opslag voor de gereedschapskosten per order (Supabase).

Tabellen: gereedschap_artikelen, gereedschap_boekingen, gereedschap_prijzen
          (aanmaken met sql/2026-12-gereedschap-kosten.sql).
Prijzen zijn finance-gegevens: de database laat alleen de afgesproken adressen ze lezen.
"""

import datetime as dt

import streamlit as st

from utils.barcode import normaliseer
from utils.gereedschap_opslag import huidige_email


def _sb():
    return st.session_state.supabase


@st.cache_data(ttl=120, show_spinner=False)
def laad_artikelen():
    """Alle gereedschap (code, omschrijving), op code."""
    antwoord = _sb().table("gereedschap_artikelen").select("code, omschrijving, is_wisselplaat, snijkanten_per_plaat, soort").order("code").execute()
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
    """Prijzen per stuk (nieuw en nageslepen); alleen te lezen voor de afgesproken adressen."""
    try:
        return (_sb().table("gereedschap_prijzen").select("code, prijs, prijs_nageslepen")
                .execute().data or [])
    except Exception:  # sql/2026-12-gereedschap-nageslepen.sql nog niet uitgevoerd
        return _sb().table("gereedschap_prijzen").select("code, prijs").execute().data or []


@st.cache_data(ttl=120, show_spinner=False)
def laad_barcodes():
    """{barcode: gereedschapcode}"""
    rijen = _sb().table("gereedschap_barcodes").select("barcode, code").execute().data or []
    return {r["barcode"]: r["code"] for r in rijen}


def koppel_barcode(barcode, code):
    """Een barcode (getal) koppelen aan een gereedschap; mag iedereen. Bestaat hij al: laten staan."""
    try:
        _sb().table("gereedschap_barcodes").insert({
            "barcode": normaliseer(barcode), "code": code, "ingevoerd_door": huidige_email(),
        }).execute()
    except Exception:
        pass  # al gekoppeld (alleen de beheerder wijzigt een koppeling)
    laad_barcodes.clear()


def wis_cache():
    laad_barcodes.clear()
    laad_artikelen.clear()
    laad_boekingen.clear()
    laad_prijzen.clear()


def voeg_artikel_toe(code, omschrijving, is_wisselplaat=False, snijkanten_per_plaat=None, soort=None):
    """Nieuw gereedschap in de lijst (mag iedereen)."""
    _sb().table("gereedschap_artikelen").insert({
        "code": code.strip(),
        "omschrijving": (omschrijving or "").strip() or None,
        "is_wisselplaat": bool(is_wisselplaat),
        "snijkanten_per_plaat": int(snijkanten_per_plaat) if is_wisselplaat and snijkanten_per_plaat else None,
        "soort": (soort or "").strip() or None,
        "ingevoerd_door": huidige_email(),
    }).execute()
    wis_cache()


def bewaar_wisselplaten(instellingen):
    """{code: (is_wisselplaat, snijkanten_per_plaat)} aanpassen. Alleen de beheerder (database)."""
    for code, (is_plaat, kanten) in instellingen.items():
        _sb().table("gereedschap_artikelen").update({
            "is_wisselplaat": bool(is_plaat),
            "snijkanten_per_plaat": int(kanten) if is_plaat and kanten else None,
        }).eq("code", code).execute()
    laad_artikelen.clear()


def bewaar_soorten(soorten):
    """{code: soort of None} aanpassen. Alleen de beheerder (database)."""
    for code, soort in soorten.items():
        _sb().table("gereedschap_artikelen").update({"soort": soort or None}).eq("code", code).execute()
    laad_artikelen.clear()


def boek(ordernummer, artikelnummer, code, aantal, bewerkingsplaats=None, machine=None,
         snijkanten_gebruikt=None, nageslepen=False):
    """Gereedschap boeken op een order (bewerking en machine), onder het adres van de ingelogde gebruiker."""
    rij = {
        "ordernummer": str(ordernummer).strip(),
        "artikelnummer": (str(artikelnummer).strip() or None) if artikelnummer else None,
        "code": code,
        "aantal": aantal,
        "bewerkingsplaats": bewerkingsplaats or None,
        "machine": machine or None,
        "snijkanten_gebruikt": int(snijkanten_gebruikt) if snijkanten_gebruikt else None,
        "geboekt_door": huidige_email(),
    }
    if nageslepen:  # alleen meesturen als het nodig is (kolom uit de nageslepen-SQL)
        rij["nageslepen"] = True
    _sb().table("gereedschap_boekingen").insert(rij).execute()
    laad_boekingen.clear()


def verwijder_boeking(boeking_id):
    _sb().table("gereedschap_boekingen").delete().eq("id", boeking_id).execute()
    laad_boekingen.clear()


def bewaar_prijzen(prijzen):
    """
    {code: (nieuwprijs, prijs na naslijpen)}; None = geen prijs. Beide None verwijdert de
    regel. Alleen de beheerder (database).
    """
    nu = dt.datetime.now(dt.timezone.utc).isoformat()
    rijen = []
    for code, (prijs, nageslepen) in prijzen.items():
        if prijs is None and nageslepen is None:
            _sb().table("gereedschap_prijzen").delete().eq("code", code).execute()
            continue
        rij = {"code": code, "prijs": None if prijs is None else float(prijs), "bijgewerkt": nu}
        rij["prijs_nageslepen"] = None if nageslepen is None else float(nageslepen)
        rijen.append(rij)
    for start in range(0, len(rijen), 500):
        _sb().table("gereedschap_prijzen").upsert(rijen[start:start + 500], on_conflict="code").execute()
    laad_prijzen.clear()


def neem_import_over(regels):
    """
    Uit de import: nieuw gereedschap in de lijst zetten en alle nieuwe prijzen opslaan
    (een gereedschapslijst zonder prijzen zet alleen het nieuwe gereedschap erin).
    regels = [{"code", "omschrijving", "status", "oud", "nieuw", "oud_nageslepen",
    "nieuw_nageslepen"}] (alleen de te wijzigen regels). Een prijs die niet in het bestand
    staat, blijft zoals hij was.
    """
    email = huidige_email()  # één keer: elke vraag gaat naar de server (anders duurt het minuten)
    nieuw = [{"code": r["code"], "omschrijving": r.get("omschrijving") or None,
              "ingevoerd_door": email}
             for r in regels if r["status"] == "Nieuw"]
    for start in range(0, len(nieuw), 500):  # in delen: een lijst kan duizenden regels hebben
        _sb().table("gereedschap_artikelen").insert(nieuw[start:start + 500]).execute()
    prijzen = {}
    for r in regels:
        if r.get("nieuw") is None and r.get("nieuw_nageslepen") is None:
            continue
        prijzen[r["code"]] = (
            r["nieuw"] if r.get("nieuw") is not None else r.get("oud"),
            r["nieuw_nageslepen"] if r.get("nieuw_nageslepen") is not None else r.get("oud_nageslepen"),
        )
    if prijzen:
        bewaar_prijzen(prijzen)
    koppelingen = {normaliseer(r["barcode"]): r["code"] for r in regels
                   if r.get("barcode") and r.get("barcode_nieuw")}
    rijen = [{"barcode": b, "code": c, "ingevoerd_door": huidige_email()}
             for b, c in koppelingen.items() if b]
    for start in range(0, len(rijen), 500):
        _sb().table("gereedschap_barcodes").upsert(rijen[start:start + 500],
                                                    on_conflict="barcode").execute()
    laad_barcodes.clear()
    laad_artikelen.clear()
