import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from utils import assemblage
from utils import kaart_stijl as ks
from utils.assemblage_print import maak_pdf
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
    bijgewerkt_tekst = datum.strftime('%d-%m-%Y %H:%M')
except Exception:
    bijgewerkt_tekst = str(bijgewerkt)
st.caption(f"Laatst bijgewerkt: {bijgewerkt_tekst}")

KLANT = ("Klantnaam", "klant")
PROJECT = ("Projectnr.", "project")
ARTIKEL = ("Artikelnummer", "artikelnummer")
OMSCHRIJVING = ("Omschrijving", "omschrijving")
PRODUCTIE = ("Productienr.", "productienummer")


def toon(keuze, rijvelden, kolom, waarde="nog", sectie=""):
    """Tabel op het scherm; geeft dezelfde tabel terug voor de print."""
    kolommen, rijen = assemblage.draaitabel(keuze, rijvelden, kolom, waarde)
    namen = [kopje for kopje, _ in rijvelden] + kolommen + ["Totaal"]
    if not rijen:
        st.info("Geen orders.")
    else:
        # Alles als tekst, zodat lege vakjes ook echt leeg zijn
        tabel = pd.DataFrame(rijen, columns=namen, dtype=object).fillna("").astype(str)
        st.dataframe(tabel, hide_index=True, width="stretch",
                     height=min(38 + 35 * len(tabel), 640))
    return sectie, namen, len(rijvelden), rijen


def printknop(vak, naam, zoek, *secties, een_pagina=False):
    """Knop die de tabel(len) van dit tabblad als PDF (A3 liggend) geeft."""
    nu = dt.datetime.now(ZoneInfo("Europe/Amsterdam"))
    delen = [f"Bijgewerkt: {bijgewerkt_tekst}", f"Geprint: {nu:%d-%m-%Y %H:%M}"]
    if zoek:
        delen.append(f"Zoeken: {zoek}")
    vak.download_button(
        "Print op A3 (PDF)",
        # De PDF wordt pas gemaakt als er op de knop wordt getikt
        data=lambda: maak_pdf(f"Assemblageplanning - {naam}", "  ·  ".join(delen), secties, een_pagina),
        file_name=f"Assemblage {naam} {nu:%d-%m-%Y}.pdf",
        mime="application/pdf",
        on_click="ignore",
        icon=":material/print:",
        key=f"print_{naam}",
    )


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
        knop = st.container()
        printknop(knop, "Planning GW", zoek,
                  toon(assemblage.planning_keuze(gekozen, "gw", vandaag),
                       [KLANT, PROJECT, ARTIKEL, OMSCHRIJVING, PRODUCTIE, ("PM+TWS", "pm_tws")],
                       assemblage.dag_kolom),
                  een_pagina=True)
    with thg:
        st.caption("Nog te produceren: te laat, deze week en de 2 weken erna.")
        knop = st.container()
        printknop(knop, "Planning THG", zoek,
                  toon(assemblage.planning_keuze(gekozen, "thg", vandaag),
                       [KLANT, ARTIKEL, PROJECT, PRODUCTIE], assemblage.dag_kolom),
                  een_pagina=True)
    with overzicht:
        knop = st.container()
        st.subheader("Nog te produceren per week")
        per_week = toon([o for o in gekozen
                         if o["nog"] != 0 and assemblage.is_gw(o["artikelnummer"], o["omschrijving"])],
                        [KLANT, ARTIKEL, OMSCHRIJVING], assemblage.week_kolom,
                        sectie="Nog te produceren per week")
        st.subheader("Speciale lak")
        lak = toon([o for o in gekozen if o["nog"] != 0 and assemblage.is_lak(o["artikelnummer"])],
                   [ARTIKEL, KLANT, OMSCHRIJVING], assemblage.week_kolom, sectie="Speciale lak")
        printknop(knop, "Overzicht GW", zoek, per_week, lak)
    with gereed:
        weken = st.number_input("Aantal weken terugkijken", min_value=0, max_value=52, value=4)
        knop = st.container()
        printknop(knop, "Gereed GW", zoek,
                  toon(assemblage.gereed_keuze(gekozen, vandaag, int(weken)),
                       [ARTIKEL, OMSCHRIJVING, KLANT, PROJECT, PRODUCTIE, ("PM+TWS", "pm_tws")],
                       assemblage.dag_kolom, "gemaakt"))

planning()
