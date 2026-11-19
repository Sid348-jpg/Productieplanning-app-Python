import pandas as pd
import streamlit as st

from utils.opslag import laad_gegevens

IN_PRODUCTIE = "🟢 In productie"
GESTOPT = "🟠 Gestopt"
GEPLAND = "🟣 Gepland"
GEREED = "🔵 Order Gereed"

# Belangrijkste status eerst
STATUS_VOLGORDE = [IN_PRODUCTIE, GESTOPT, GEPLAND, GEREED]


def _sleutel(order, plaats):
    return (str(order).strip(), str(plaats).strip())


def _haal_tabel(naam):
    try:
        antwoord = st.session_state.supabase.table(naam).select("*").execute()
        return pd.DataFrame(antwoord.data)
    except Exception:
        return pd.DataFrame()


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
        for _, rij in afkeur.iterrows():
            gereed.add(_sleutel(rij["productieordernr"], rij["bewerkingsplaats"]))

    # Laatste start per bewerking
    laatste_start = {}
    if not starts.empty and {
        "productieordernr",
        "bewerkingsplaats",
        "gestart_op",
    } <= set(starts.columns):
        starts = starts.sort_values("gestart_op")
        for _, rij in starts.iterrows():
            laatste_start[_sleutel(rij["productieordernr"], rij["bewerkingsplaats"])] = rij

    def bepaal(rij):
        sleutel = _sleutel(rij["productienummer"], rij["plaats"])
        if sleutel in gereed:
            return GEREED
        if sleutel in laatste_start:
            start = laatste_start[sleutel]
            if pd.isna(start.get("gestopt_op")):
                return IN_PRODUCTIE
            return GESTOPT
        return GEPLAND

    planning["app_status"] = planning.apply(bepaal, axis=1)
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