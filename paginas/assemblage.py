import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from utils import assemblage
from utils import kaart_stijl as ks
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens

ks.pagina_stijl()
pagina_kop("paginas/assemblage.py")

orders, bijgewerkt = laad_gegevens(assemblage.NAAM)

if not orders or "nog" not in orders[0]:
    st.info("Importeer de assemblage-export (opnieuw) via Gegevensbeheer.")
    st.stop()

try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}")
except Exception:
    st.caption(f"Laatst bijgewerkt: {bijgewerkt}")

KLANT = ("Klantnaam", "klant")
PROJECT = ("Projectnr.", "project")
ARTIKEL = ("Artikelnummer", "artikelnummer")
OMSCHRIJVING = ("Omschrijving", "omschrijving")
PRODUCTIE = ("Productienr.", "productienummer")


def toon(keuze, rijvelden, kolom, waarde="nog"):
    kolommen, rijen = assemblage.draaitabel(keuze, rijvelden, kolom, waarde)
    if not rijen:
        st.info("Geen orders.")
        return
    namen = [kopje for kopje, _ in rijvelden] + kolommen + ["Totaal"]
    # Alles als tekst, zodat lege vakjes ook echt leeg zijn
    tabel = pd.DataFrame(rijen, columns=namen, dtype=object).fillna("").astype(str)
    st.dataframe(tabel, hide_index=True, width="stretch",
                 height=min(38 + 35 * len(tabel), 640))


@st.fragment
def planning():
    zoek = st.text_input("Zoeken", placeholder="Klant, artikel, omschrijving, project of order")
    gekozen = [
        o for o in orders
        if not zoek or zoek.lower() in " ".join(
            (o["klant"], o["artikelnummer"], o["omschrijving"], o["project"], o["productienummer"])
        ).lower()
    ]
    vandaag = dt.datetime.now(ZoneInfo("Europe/Amsterdam")).date()
    gw, thg, overzicht, gereed = st.tabs(["Planning GW", "Planning THG", "Overzicht GW", "Gereed GW"])

    with gw:
        st.caption("Nog te produceren: te laat, deze week en de 2 weken erna.")
        toon(assemblage.planning_keuze(gekozen, "gw", vandaag),
             [KLANT, PROJECT, ARTIKEL, OMSCHRIJVING, PRODUCTIE, ("PM+TWS", "pm_tws")],
             assemblage.dag_kolom)
    with thg:
        st.caption("Nog te produceren: te laat, deze week en de 2 weken erna.")
        toon(assemblage.planning_keuze(gekozen, "thg", vandaag),
             [KLANT, ARTIKEL, PROJECT, PRODUCTIE], assemblage.dag_kolom)
    with overzicht:
        st.subheader("Nog te produceren per week")
        toon([o for o in gekozen
              if o["nog"] != 0 and assemblage.is_gw(o["artikelnummer"], o["omschrijving"])],
             [KLANT, ARTIKEL, OMSCHRIJVING], assemblage.week_kolom)
        st.subheader("Speciale lak")
        toon([o for o in gekozen if o["nog"] != 0 and assemblage.is_lak(o["artikelnummer"])],
             [ARTIKEL, KLANT, OMSCHRIJVING], assemblage.week_kolom)
    with gereed:
        weken = st.number_input("Aantal weken terugkijken", min_value=0, max_value=52, value=4)
        toon(assemblage.gereed_keuze(gekozen, vandaag, int(weken)),
             [ARTIKEL, OMSCHRIJVING, KLANT, PROJECT, PRODUCTIE, ("PM+TWS", "pm_tws")],
             assemblage.dag_kolom, "gemaakt")


planning()
