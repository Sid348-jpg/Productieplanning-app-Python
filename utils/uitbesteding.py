"""
Uitbesteed werk (harderij, verzinken) per productieorder, uit de tabel 'uitbesteding'
(gevuld door auto_import.py uit TOTINKOOP_UB_*.txt).
"""
import datetime as dt

import streamlit as st

from utils.importeren import basis_productienummer
from utils.opslag import ONTHOUDEN, data_versie


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _open_regels(_versie):
    """Alle nog niet ontvangen uitbestede regels; leeg bij een fout (de app werkt dan gewoon door)."""
    try:
        supabase = st.session_state.supabase
        regels, van, stap = [], 0, 1000
        while True:
            data = (
                supabase.table("uitbesteding")
                .select("productienummer, bewerking, leverancier, verwacht, besteld_ja")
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
