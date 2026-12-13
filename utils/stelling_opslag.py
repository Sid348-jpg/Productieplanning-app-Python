"""
Wat er op de plekken van de verspaning ligt (Dashboard / plattegrond): ophalen en opslaan in Supabase.

Tabel verspaning_dragers (sql/2026-12-plattegrond-plaatsen.sql): bakken en pallets, per regel
soort (bak/pallet), artikelnummer, PO-nummer en aantal bakken/pallets. Meerdere regels per plek.

Tabel verspaning_bundels (sql/2026-12-verspaning-bundels.sql): per plek kunnen meerdere
bundels liggen. Per bundel: soort materiaal, diameter (mm), lengte (mm), aantal staven,
PO-nummer en artikelnummer (beide niet verplicht).
Toegang volgens de Row Level Security: iedereen leest; de beheerder en wie het vinkje
"Mag materiaal plaatsen" heeft (Beheer > Gebruikers) schrijven.
"""

import datetime as dt

import streamlit as st

from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie

TABEL = "verspaning_bundels"
KOLOMMEN = "id, locatie, materiaalsoort, diameter, lengte, aantal, po_nummer, artikelnummer"
TABEL_DRAGERS = "verspaning_dragers"
KOLOMMEN_DRAGERS = "id, locatie, soort, artikelnummer, po_nummer, aantal"


class GeenToegang(Exception):
    """De tabel bestaat (nog) niet of kon niet worden gelezen."""


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _bundels(versie):
    try:
        antwoord = st.session_state.supabase.table(TABEL).select(KOLOMMEN).order("id").execute()
    except Exception as fout:  # niet onthouden: de volgende keer opnieuw proberen
        raise GeenToegang(str(fout)) from fout
    return antwoord.data or []


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _dragers(versie):
    try:
        antwoord = st.session_state.supabase.table(TABEL_DRAGERS).select(KOLOMMEN_DRAGERS).order("id").execute()
    except Exception as fout:  # niet onthouden: de volgende keer opnieuw proberen
        raise GeenToegang(str(fout)) from fout
    return antwoord.data or []


def per_locatie(bundels, dragers, omschrijvingen):
    """
    Woordenboek locatie -> lijst van wat er ligt (oudste eerst): bundels (soort 'materiaal') en daarna
    bakken/pallets, elk met de omschrijving van het artikel erbij. Zonder Streamlit, zodat het te testen is.
    """
    uitkomst = {}
    for soort_standaard, rijen in (("materiaal", bundels), (None, dragers)):
        for r in rijen or []:
            item = {**r, "soort": r.get("soort") or soort_standaard or "bak",
                    "omschrijving": omschrijvingen.get(r.get("artikelnummer") or "", "")}
            uitkomst.setdefault(r["locatie"], []).append(item)
    return uitkomst


def inhoud_per_locatie(omschrijvingen):
    """
    Alles wat op de plekken ligt (bundels, bakken, pallets), per locatie. Geeft (inhoud, melding):
    melding is None als alles gelezen kon worden, anders welke tabel ontbreekt (die telt dan als leeg).
    """
    meldingen = []
    try:
        bundels = _bundels(data_versie())
    except GeenToegang:
        bundels = []
        meldingen.append("sql/2026-12-verspaning-bundels.sql")
    try:
        dragers = _dragers(data_versie())
    except GeenToegang:
        dragers = []
        meldingen.append("sql/2026-12-plattegrond-plaatsen.sql")
    return per_locatie(bundels, dragers, omschrijvingen), (" en ".join(meldingen) or None)


def voeg_bundel_toe(locatie, materiaalsoort, diameter, lengte, aantal, po_nummer="", artikelnummer=""):
    """Legt een extra bundel op een plek (wat er al lag blijft liggen)."""
    st.session_state.supabase.table(TABEL).insert(
        {
            "locatie": locatie,
            "materiaalsoort": materiaalsoort.strip(),
            "diameter": diameter,
            "lengte": lengte,
            "aantal": aantal,
            "po_nummer": (po_nummer or "").strip(),
            "artikelnummer": artikelnummer or "",
            "geplaatst_door": st.session_state.gebruiker,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
    ).execute()
    nieuwe_versie()


def voeg_drager_toe(locatie, soort, artikelnummer, po_nummer, aantal):
    """Zet een of meer bakken/pallets op een plek (wat er al stond blijft staan)."""
    st.session_state.supabase.table(TABEL_DRAGERS).insert(
        {
            "locatie": locatie,
            "soort": soort,
            "artikelnummer": artikelnummer,
            "po_nummer": (po_nummer or "").strip(),
            "aantal": int(aantal),
            "geplaatst_door": st.session_state.gebruiker,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
    ).execute()
    nieuwe_versie()


def haal_weg(item):
    """Haalt een bundel, bak of pallet weg (één regel)."""
    tabel = TABEL if (item.get("soort") or "materiaal") == "materiaal" else TABEL_DRAGERS
    st.session_state.supabase.table(tabel).delete().eq("id", item["id"]).execute()
    nieuwe_versie()
