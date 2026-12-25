import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from components.assemblage_tabel import assemblage_tabel
from components.volg_uitleg import volg_uitleg
from components.volg_venster import assemblage_venster
from utils import assemblage
from utils import assemblage_opslag as vinkopslag
from utils import kaart_stijl as ks
from utils import volg_opslag
from utils.assemblage_print import maak_pdf
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.volg_melding import ASSEMBLAGE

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


# Per planning: (statussen, korte kopjes zodat er op de tablet ruimte overblijft, uitleg van de kleuren)
VINKJES = {
    "gw": (assemblage.STATUSSEN, assemblage.KORT,
           ":blue-badge[Bouw] :violet-badge[Spuit] :orange-badge[Afbouw] :green-badge[Gereed]"),
    "thg": (assemblage.STATUSSEN_THG, ["Start", "Gereed"],
            ":blue-badge[Start] :green-badge[Gereed]"),
}


def vink(naam, sleutels, statussen):
    """Opslaan wat in de tabel is aan- of uitgevinkt."""
    soorten = VINKJES[naam][0]
    nummer, gekozen, aan = st.session_state[f"tabel_{naam}"]["vink"]
    sleutel = sleutels[nummer]
    huidig = statussen.get(sleutel)
    kopje = next(k for status, k, _, _ in soorten if status == gekozen)
    status = assemblage.nieuwe_status(huidig, {kopje: aan}, soorten)
    if status != huidig:
        try:
            vinkopslag.bewaar_status(sleutel, status)
        except Exception as fout:
            st.session_state.vink_fout = f"Vinkje niet opgeslagen: {fout}"
    # Tabel opnieuw tekenen, zodat er per regel maar één vinkje aan staat
    st.session_state.vink_teller = st.session_state.get("vink_teller", 0) + 1


def kies_artikel(naam, sleutels):
    """Tik op een artikelnummer: onthouden welke order; het venster opent in planning()."""
    sleutel = sleutels[st.session_state[f"tabel_{naam}"]["artikel"]]
    st.session_state.assemblage_order = next(
        o for o in orders if (o["productienummer"], o["artikelnummer"]) == sleutel)


def toon(naam, keuze, rijvelden, kolom, waarde="nog", sectie="", vinkjes=False, smal=False, kleur=False):
    """Tabel op het scherm; geeft dezelfde tabel terug voor de print."""
    kolommen, rijen = assemblage.draaitabel(keuze, rijvelden, kolom, waarde)
    namen = [kopje for kopje, _ in rijvelden] + kolommen + ["Totaal"]
    if not rijen:
        st.info("Geen orders.")
    else:
        statussen = vinkopslag.laad_status() if vinkjes else None
        soorten, kort = VINKJES[naam][:2] if vinkjes else (assemblage.STATUSSEN, ())
        gezet = vinkopslag.laad_status() if kleur else None  # overzichten: alleen de kleuren
        vakken = None if gezet is None else assemblage.vak_statussen(keuze, rijvelden, kolom, gezet)
        gevolgd = volg_opslag.laad_gevolgd(ASSEMBLAGE) if vinkjes else None
        tabel = assemblage.tabel_html(namen, rijen, len(rijvelden), statussen,
                                      st.session_state.get("mag_assemblage", False), soorten, kort, smal, vakken,
                                      gevolgd)
        sleutels = [] if statussen is None and gevolgd is None else [assemblage.sleutel(r) for r in rijen]
        assemblage_tabel(tabel, st.session_state.get("vink_teller", 0), f"tabel_{naam}",
                         lambda: vink(naam, sleutels, statussen),
                         lambda: kies_artikel(naam, sleutels))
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
    if "vink_fout" in st.session_state:
        st.error(st.session_state.pop("vink_fout"))
    met_vinkjes = vinkopslag.laad_status() is not None
    email = str(st.session_state.get("gebruiker") or "").lower()
    gw, thg, overzicht, overzicht_thg, gereed = st.tabs(
        ["Planning GW", "Planning THG", "Overzicht GW", "Overzicht THG", "Gereed GW"],
        default="Planning THG" if email in assemblage.THG_EERST else None)

    if volg_opslag.laad_gevolgd(ASSEMBLAGE) is not None:
        volg_uitleg()

    if "assemblage_order" in st.session_state:
        assemblage_venster(st.session_state.pop("assemblage_order"))

    with gw:
        st.caption("Nog te produceren: te laat, deze week en de 4 weken erna.")
        if met_vinkjes:
            st.markdown(VINKJES["gw"][2])
        knop = st.container()
        printknop(knop, "Planning GW", zoek,
                  toon("gw", assemblage.planning_keuze(gekozen, "gw", vandaag),
                       [KLANT, PROJECT, ARTIKEL, OMSCHRIJVING, PRODUCTIE, ("PM+TWS", "pm_tws")],
                       assemblage.dag_kolom, vinkjes=True, smal=True),
                  een_pagina=True)
    with thg:
        st.caption("Nog te produceren: te laat, deze week en de 4 weken erna.")
        if met_vinkjes:
            st.markdown(VINKJES["thg"][2])
        knop = st.container()
        printknop(knop, "Planning THG", zoek,
                  toon("thg", assemblage.planning_keuze(gekozen, "thg", vandaag),
                       [KLANT, ARTIKEL, PROJECT, PRODUCTIE], assemblage.dag_kolom, vinkjes=True),
                  een_pagina=True)
    with overzicht:
        if met_vinkjes:
            st.markdown(VINKJES["gw"][2])
        knop = st.container()
        st.subheader("Nog te produceren per week")
        per_week = toon("overzicht", [o for o in gekozen
                         if o["nog"] != 0 and assemblage.is_gw(o["artikelnummer"], o["omschrijving"])],
                        [KLANT, ARTIKEL, OMSCHRIJVING], assemblage.week_kolom,
                        sectie="Nog te produceren per week", kleur=True)
        st.subheader("Speciale lak")
        lak = toon("lak", [o for o in gekozen if o["nog"] != 0 and assemblage.is_lak(o["artikelnummer"])],
                   [ARTIKEL, KLANT, OMSCHRIJVING], assemblage.week_kolom, sectie="Speciale lak")
        printknop(knop, "Overzicht GW", zoek, per_week, lak)
    with overzicht_thg:
        if met_vinkjes:
            st.markdown(VINKJES["thg"][2])
        knop = st.container()
        st.subheader("Nog te produceren per week")
        printknop(knop, "Overzicht THG", zoek,
                  toon("overzicht_thg", [o for o in gekozen
                        if o["nog"] != 0 and assemblage.is_thg(o["artikelnummer"])],
                       [KLANT, ARTIKEL, OMSCHRIJVING], assemblage.week_kolom,
                       sectie="Nog te produceren per week", kleur=True))
    with gereed:
        weken = st.number_input("Aantal weken terugkijken", min_value=0, max_value=52, value=4)
        knop = st.container()
        printknop(knop, "Gereed GW", zoek,
                  toon("gereed", assemblage.gereed_keuze(gekozen, vandaag, int(weken)),
                       [ARTIKEL, OMSCHRIJVING, KLANT, PROJECT, PRODUCTIE, ("PM+TWS", "pm_tws")],
                       assemblage.dag_kolom, "gemaakt"))

planning()
