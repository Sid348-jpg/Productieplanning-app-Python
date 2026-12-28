"""
Wat er op de plekken van de verspaning ligt (Dashboard / plattegrond): ophalen en opslaan in Supabase.

Tabel verspaning_dragers (sql/2026-12-plattegrond-plaatsen.sql): bakken en pallets, per regel
soort (bak/pallet), artikelnummer, PO-nummer en aantal bakken/pallets. Meerdere regels per plek.

Tabel verspaning_bundels (sql/2026-12-verspaning-bundels.sql): per plek kunnen meerdere
bundels liggen. Per bundel: soort materiaal, diameter (mm), lengte (mm), aantal staven,
PO-nummer en artikelnummer (beide niet verplicht).
Toegang volgens de Row Level Security: iedereen leest; de beheerder en wie het vinkje
"Mag materiaal plaatsen" heeft (Beheer > Gebruikers) schrijven.

Historie (sql/2026-12-plekken-historie.sql): weghalen wist niets, maar zet weggehaald_op. Alleen regels
zonder weggehaald_op liggen er nog. Start een order op een machine, dan zet de database (trigger op
order_starts) weggehaald_op bij alle plekken van die order. Zo is te zien hoe lang een order waar stond.
"""

import datetime as dt

import streamlit as st

from utils.alle_regels import alle_regels
from utils.opslag import ONTHOUDEN, data_versie, nieuwe_versie

TABEL = "verspaning_bundels"
KOLOMMEN = "id, locatie, materiaalsoort, diameter, lengte, aantal, po_nummer, artikelnummer, bijgewerkt"
TABEL_DRAGERS = "verspaning_dragers"
KOLOMMEN_DRAGERS = "id, locatie, soort, artikelnummer, po_nummer, aantal, bijgewerkt"
KOLOMMEN_HISTORIE = "locatie, artikelnummer, po_nummer, bijgewerkt, weggehaald_op, weggehaald_door"
HISTORIE_DAGEN = 90


class WeghalenMislukt(Exception):
    """Het weghalen is niet bewaard: de regel was al weg of de database liet het niet toe (rechten)."""


class GeenToegang(Exception):
    """De tabel bestaat (nog) niet of kon niet worden gelezen."""


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _bundels(versie):
    try:
        antwoord = (
            st.session_state.supabase.table(TABEL).select(KOLOMMEN)
            .is_("weggehaald_op", "null").order("id").execute()
        )
    except Exception as fout:  # niet onthouden: de volgende keer opnieuw proberen
        raise GeenToegang(str(fout)) from fout
    return antwoord.data or []


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _dragers(versie):
    try:
        antwoord = (
            st.session_state.supabase.table(TABEL_DRAGERS).select(KOLOMMEN_DRAGERS)
            .is_("weggehaald_op", "null").order("id").execute()
        )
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
        meldingen.append("sql/2026-12-verspaning-bundels.sql (en sql/2026-12-plekken-historie.sql)")
    try:
        dragers = _dragers(data_versie())
    except GeenToegang:
        dragers = []
        meldingen.append("sql/2026-12-plattegrond-plaatsen.sql (en sql/2026-12-plekken-historie.sql)")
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
    """
    Haalt een bundel, bak of pallet weg (één regel). De regel blijft bewaard met weggehaald_op.
    Supabase geeft bij een geweigerde of al uitgevoerde wijziging geen fout maar nul regels terug:
    dat melden we als WeghalenMislukt, zodat de app niet ten onrechte "weggehaald" zegt.
    """
    tabel = TABEL if (item.get("soort") or "materiaal") == "materiaal" else TABEL_DRAGERS
    try:
        antwoord = (
            st.session_state.supabase.table(tabel).update(
                {
                    "weggehaald_op": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "weggehaald_door": st.session_state.gebruiker,
                }
            ).eq("id", item["id"]).is_("weggehaald_op", "null").execute()
        )
    finally:
        nieuwe_versie()  # ook bij een fout: de plattegrond toont dan weer wat er echt staat
    if not antwoord.data:
        raise WeghalenMislukt(item["id"])


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _historie(versie):
    """Alle plaatsingen (bundels, bakken, pallets) van de laatste HISTORIE_DAGEN dagen, ook weggehaalde."""
    vanaf = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=HISTORIE_DAGEN)).isoformat()
    supabase = st.session_state.supabase
    rijen = []
    for tabel in (TABEL, TABEL_DRAGERS):
        rijen += alle_regels(
            lambda: supabase.table(tabel).select(KOLOMMEN_HISTORIE)
            .gte("bijgewerkt", vanaf).neq("po_nummer", "")
        )
    return rijen


def historie():
    """Plaatsingen met een PO-nummer van de laatste HISTORIE_DAGEN dagen; None als het niet gelezen kon worden."""
    try:
        return _historie(data_versie())
    except Exception:  # niet onthouden: de volgende keer opnieuw proberen
        return None
