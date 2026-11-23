import pandas as pd
import streamlit as st

from utils.opslag import laad_gegevens

IN_PRODUCTIE = "🟢 In productie"
GESTOPT = "🟠 Gestopt"
GEPLAND = "🟣 Gepland"
GEREED = "🔵 Order Gereed"

# Belangrijkste status eerst
STATUS_VOLGORDE = [IN_PRODUCTIE, GESTOPT, GEPLAND, GEREED]

# Bewerkingsplaatsen die zijn samengevoegd (oud -> nieuw)
PLAATS_OMZETTEN = {
    "DR0041": "DR0042",
    "FR001": "FR003",
}


def _order_netjes(order):
    """Ordernummer altijd op dezelfde manier: zonder spaties, zonder .0 en zonder /001."""
    if order is None or (not isinstance(order, str) and pd.isna(order)):
        return ""
    tekst = str(order).strip()
    if tekst.endswith(".0"):
        tekst = tekst[:-2]
    if "/" in tekst:
        tekst = tekst.split("/")[0].strip()
    return tekst


def _plaats_netjes(plaats):
    """Bewerkingsplaats altijd op dezelfde manier, met DR0041 -> DR0042 en FR001 -> FR003."""
    if plaats is None or (not isinstance(plaats, str) and pd.isna(plaats)):
        return ""
    tekst = str(plaats).strip().upper()
    return PLAATS_OMZETTEN.get(tekst, tekst)


def _sleutel(order, plaats):
    return (_order_netjes(order), _plaats_netjes(plaats))


def _is_leeg(waarde):
    """True als er geen stoptijd is (None, NaN of lege tekst)."""
    if waarde is None:
        return True
    if isinstance(waarde, str):
        return waarde.strip() == ""
    return pd.isna(waarde)


@st.cache_data(ttl=300, show_spinner=False)
def _haal_tabel_uit_supabase(naam):
    # Geen try/except hier: bij een fout onthoudt Streamlit niets
    antwoord = st.session_state.supabase.table(naam).select("*").execute()
    return pd.DataFrame(antwoord.data)


def _haal_tabel(naam):
    """Tabel ophalen; 5 minuten onthouden zodat de app niet bij elke klik Supabase vraagt."""
    try:
        return _haal_tabel_uit_supabase(naam)
    except Exception:
        return pd.DataFrame()


def wis_status_cache():
    """Onthouden starts en gereedmeldingen vergeten (na Order starten/stoppen of gereedmelden)."""
    _haal_tabel_uit_supabase.clear()


def status_per_bewerking():
    """Geeft de planning terug met een extra kolom 'app_status'."""
    data, bijgewerkt = laad_gegevens("weekbezetting")
    if not data:
        return pd.DataFrame()

    planning = pd.DataFrame(data)
    starts = _haal_tabel("order_starts")
    afkeur = _haal_tabel("afkeur_registraties")

    # Welke bewerkingen zijn gereedgemeld?
    gereed = set()
    if not afkeur.empty and {"productieordernr", "bewerkingsplaats"} <= set(
        afkeur.columns
    ):
        if "gereed" in afkeur.columns:
            afkeur = afkeur[afkeur["gereed"] == True]
        gereed = {
            _sleutel(order, plaats)
            for order, plaats in zip(
                afkeur["productieordernr"], afkeur["bewerkingsplaats"]
            )
        }

    # Laatste start per bewerking: sleutel -> gestopt_op (leeg = nog bezig)
    laatste_stop = {}
    if not starts.empty and {
        "productieordernr",
        "bewerkingsplaats",
        "gestart_op",
    } <= set(starts.columns):
        starts = starts.sort_values("gestart_op")
        if "gestopt_op" in starts.columns:
            gestopt = list(starts["gestopt_op"])
        else:
            gestopt = [None] * len(starts)
        # Omdat gesorteerd is op gestart_op, blijft de laatste start over
        for order, plaats, stop in zip(
            starts["productieordernr"], starts["bewerkingsplaats"], gestopt
        ):
            laatste_stop[_sleutel(order, plaats)] = stop

    def bepaal(order, plaats):
        sleutel = _sleutel(order, plaats)
        if sleutel in gereed:
            return GEREED
        if sleutel in laatste_stop:
            if _is_leeg(laatste_stop[sleutel]):
                return IN_PRODUCTIE
            return GESTOPT
        return GEPLAND

    planning["app_status"] = [
        bepaal(order, plaats)
        for order, plaats in zip(planning["productienummer"], planning["plaats"])
    ]
    return planning


def _belangrijkste_status(planning, kolom):
    """Geeft per waarde in 'kolom' de belangrijkste status terug."""
    uitkomst = {}
    for waarde, groep in planning.groupby(kolom):
        statussen = set(groep["app_status"])
        for status in STATUS_VOLGORDE:
            if status in statussen:
                uitkomst[str(waarde).strip()] = status
                break
    return uitkomst


def status_per_artikel():
    """Geeft per artikelnummer de belangrijkste status terug."""
    planning = status_per_bewerking()
    if planning.empty:
        return {}
    return _belangrijkste_status(planning, "artikel")


def status_per_order():
    """Geeft per productieordernummer de belangrijkste status terug."""
    planning = status_per_bewerking()
    if planning.empty:
        return {}
    return _belangrijkste_status(planning, "productienummer")