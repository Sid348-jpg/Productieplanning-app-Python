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


def uitbesteed_tekst(regels, vandaag=None):
    """
    (tekst, te_laat) voor de nog open regels van een order; ('', False) als er niets openstaat.
    - besteld (Besteld = J): 'Uitbesteed: Harderij bij Bodycote, verwacht 11-01-2027'; te laat =
      verwachte datum vóór vandaag.
    - nog niet besteld (Besteld = N): 'Daarna uitbesteden: Verzinken bij Chromolux'. De inkoopdatum
      zegt dan nog niets; de order zit nog in de verspaning (status staat op de tegel zelf).
    """
    vandaag = vandaag or dt.date.today()
    weg, straks, te_laat = [], [], False
    for r in regels or []:
        tekst = f"{r.get('bewerking') or 'Uitbesteed'} bij {r.get('leverancier') or '?'}"
        if r.get("besteld_ja") is False:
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
    """{basisnummer: (tekst, te_laat)} voor alle orders die nu uitbesteed zijn."""
    per_order = open_per_order(_open_regels(data_versie()))
    return {nr: uitbesteed_tekst(regels) for nr, regels in per_order.items()}
