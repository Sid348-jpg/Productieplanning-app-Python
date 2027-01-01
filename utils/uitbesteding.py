"""
Uitbesteed werk (harderij, verzinken) per productieorder, uit de tabel 'uitbesteding'
(gevuld door auto_import.py uit TOTINKOOP_UB_*.txt).
"""
import datetime as dt
import re

import streamlit as st

from utils.alle_regels import alle_regels
from utils.importeren import basis_productienummer
from utils.opslag import ONTHOUDEN, data_versie
from utils.stelling_indeling import UITBESTEED_PLEKKEN


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _open_regels(_versie):
    """Alle nog niet ontvangen uitbestede regels; leeg bij een fout (de app werkt dan gewoon door)."""
    try:
        supabase = st.session_state.supabase
        regels, van, stap = [], 0, 1000
        while True:
            data = (
                supabase.table("uitbesteding")
                .select("productienummer, bewerking, leverancier, verwacht, besteld, besteld_ja")
                .eq("open", True)
                .order("sleutel")
                .range(van, van + stap - 1)
                .execute()
                .data
                or []
            )
            regels.extend(data)
            if len(data) < stap:
                return regels
            van += stap
    except Exception:
        return []


def open_per_order(regels):
    """{basisnummer: [regels]}; een order kan meerdere bewerkingen tegelijk uitbesteed hebben."""
    uitkomst = {}
    for r in regels:
        nummer = basis_productienummer(r.get("productienummer"))
        if nummer:
            uitkomst.setdefault(nummer, []).append(r)
    return uitkomst


def harderij_volgens_artikel(artikelnummer):
    """
    Nog niet bestelde harderij: het artikelnummer bepaalt waar het heen gaat.
    Eindigt op IH -> inductie harden bij Sabo Boxtel; eindigt op CH -> inzetharden bij Bodycote.
    Anders (None): de gegevens van de inkoopregel blijven staan.
    """
    nummer = str(artikelnummer or "").strip().upper()
    if nummer.endswith("IH"):
        return "Inductie harden", "Sabo Boxtel"
    if nummer.endswith("CH"):
        return "Inzetharden", "Bodycote"
    return None


def ub_soort(artikelnummer):
    """'IH' (inductie harden), 'CH' (inzetharden) of 'EZ' (verzinken) aan het eind van het artikelnummer, anders ''."""
    nummer = re.split(r"[_ ]", str(artikelnummer or "").strip().upper())[0]
    return nummer[-2:] if nummer.endswith(("IH", "CH", "EZ")) else ""


def al_besteld(regels):
    """True als er een open regel is die al besteld is: de order staat dan op de kaart 'Uitbesteed (nu weg)'."""
    return any(r.get("besteld_ja") is not False for r in regels or [])


def uitbesteed_tekst(regels, vandaag=None, artikelnummer=None):
    """
    (tekst, te_laat) voor de nog open regels van een order; ('', False) als er niets openstaat.
    - besteld (Besteld = J): 'Uitbesteed: Harderij bij Bodycote, verwacht 11-01-2027'; te laat =
      verwachte datum vóór vandaag.
    - nog niet besteld (Besteld = N): 'Daarna uitbesteden: Verzinken bij Chromolux'. De inkoopdatum
      zegt dan nog niets; de order zit nog in de verspaning (status staat op de tegel zelf).
      Bij harderij komt de leverancier uit het artikelnummer (IH = Sabo Boxtel, CH = Bodycote).
    """
    vandaag = vandaag or dt.date.today()
    weg, straks, te_laat = [], [], False
    for r in regels or []:
        tekst = f"{r.get('bewerking') or 'Uitbesteed'} bij {r.get('leverancier') or '?'}"
        if r.get("besteld_ja") is False:
            volgens_artikel = harderij_volgens_artikel(artikelnummer) if r.get("bewerking") == "Harderij" else None
            if volgens_artikel:
                tekst = f"{volgens_artikel[0]} bij {volgens_artikel[1]}"
            straks.append(tekst)
            continue
        try:
            verwacht = dt.date.fromisoformat(str(r.get("verwacht") or "")[:10])
        except ValueError:
            verwacht = None
        if verwacht:
            tekst += f", verwacht {verwacht:%d-%m-%Y}"
            te_laat = te_laat or verwacht < vandaag
        weg.append(tekst)
    delen = []
    if weg:
        delen.append("Uitbesteed: " + " · ".join(weg))
    if straks:
        delen.append("Daarna uitbesteden: " + " · ".join(straks))
    return " | ".join(delen), te_laat


def uitbesteed_per_order():
    """{basisnummer: [open regels]} voor alle orders die nu uitbesteed zijn (of straks worden)."""
    return open_per_order(_open_regels(data_versie()))


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _ooit_besteld(_versie):
    supabase = st.session_state.supabase
    return {
        basis_productienummer(r["productienummer"])
        for r in alle_regels(
            lambda: supabase.table("uitbesteding").select("productienummer").eq("besteld_ja", True), ("sleutel",)
        )
    }


def orders_ooit_besteld():
    """Basisnummers van orders waarvan een uitbesteding besteld is, ook als die al terug is; None = niet te lezen."""
    try:
        return _ooit_besteld(data_versie())
    except Exception:
        return None


def uitbesteed_per_artikel(orders, per_order):
    """
    {artikelnummer: {'bij', 'nog'}} voor het filter op de Voorraad-pagina.
    orders = lijst met ordernummer en artikelnummer (OI_INPRO); per_order = open_per_order(...).
    'bij' = een regel is besteld (ligt bij de leverancier), 'nog' = een regel is nog niet besteld.
    """
    uitkomst = {}
    for order in orders or []:
        regels = per_order.get(basis_productienummer(order.get("ordernummer")))
        artikel = str(order.get("artikelnummer") or "").strip()
        if not regels or not artikel:
            continue
        soorten = uitkomst.setdefault(artikel, set())
        for r in regels:
            soorten.add("nog" if r.get("besteld_ja") is False else "bij")
    return uitkomst


# ---------------- Automatisch op de kaart "Uitbesteed (nu weg)" ----------------

def kaart_plek(regel):
    """'ZINK', 'SABO' of 'BODY' voor een uitbestede regel; None als er geen plek voor is."""
    if regel.get("bewerking") == "Verzinken":
        return "ZINK"
    if regel.get("bewerking") != "Harderij":
        return None
    leverancier = str(regel.get("leverancier") or "").lower()
    if "sabo" in leverancier:
        return "SABO"
    return "BODY" if "bodycote" in leverancier else None


def uitbesteed_bakken(per_order, orders, vandaag=None):
    """
    {locatie: [bakken]} voor de kaart "Uitbesteed (nu weg)": per order en leverancier één bak, vanaf de
    datum dat de inkooporder is ingevoerd (Besteld = J) tot Ontvangen = J (dan zit de regel niet meer in
    per_order). Oudste eerst op plek 1; zijn er meer orders dan plekken, dan komen ze samen op de laatste.
    per_order = open_per_order(...); orders = OI_INPRO (voor artikelnummer en omschrijving).
    """
    vandaag = vandaag or dt.date.today()
    per_nummer = {basis_productienummer(o.get("ordernummer")): o for o in orders or []}
    per_groep = {}
    for nummer, regels in per_order.items():
        for r in regels:
            groep = kaart_plek(r)
            sinds = str(r.get("besteld") or "")[:10]
            if not groep or r.get("besteld_ja") is False or sinds > vandaag.isoformat():
                continue
            bakken = per_groep.setdefault(groep, {})
            if nummer not in bakken or sinds < bakken[nummer][0]:
                bakken[nummer] = (sinds, r)
    uitkomst = {}
    for groep, bakken in per_groep.items():
        for i, (nummer, (sinds, r)) in enumerate(sorted(bakken.items(), key=lambda b: (b[1][0], b[0]))):
            order = per_nummer.get(nummer) or {}
            try:
                verwacht = f"verwacht {dt.date.fromisoformat(str(r.get('verwacht') or '')[:10]):%d-%m-%Y}"
            except ValueError:
                verwacht = ""
            code = f"{groep}-{min(i, UITBESTEED_PLEKKEN - 1) + 1}"
            uitkomst.setdefault(code, []).append({
                "soort": "bak", "locatie": code, "auto": True, "aantal": 1, "po_nummer": nummer,
                "artikelnummer": order.get("artikelnummer") or f"PO {nummer}",
                "omschrijving": " · ".join(t for t in (order.get("omschrijving"), r.get("leverancier"), verwacht) if t),
                "bijgewerkt": sinds or None,
            })
    return uitkomst
