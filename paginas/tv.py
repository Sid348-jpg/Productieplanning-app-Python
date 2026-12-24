# TV-weergave: de plattegrond om mee te kijken (tv, pc, tablet, telefoon).
# Alles is aan te tikken voor details, maar er kan niets gewijzigd worden: geen order starten of
# stoppen, geen storing melden en geen bak, pallet of materiaal plaatsen of weghalen.
# De pagina ververst zelf elke 5 minuten.
import datetime as dt
import time
from zoneinfo import ZoneInfo

import streamlit as st

from components.klikbare_tekening import klikbare_tekening
from components.venster import maak_paneelvak, open_venster, paneel_gesloten, toon_venster, venster_van_pagina
from utils import gietwerk_opslag, plek_orders, stelling_opslag
from utils import plattegrond_gegevens as pg
from utils.menu import pagina_kop
from utils.plattegrond_tekening import bovenaanzicht, ruimte_css
from utils.stelling_indeling import (
    BAK_GROEPEN, MACHINES, REKKEN, ROBOTS, SOORTEN, bakken_van_groep, item_titel, plek_info, soort_van,
)
from utils.stelling_tekening import bakken_groot, telling, vooraanzicht

VERVERS_SECONDEN = 300
VENSTER_MACHINE, VENSTER_LOCATIE, VENSTER_BAKKEN, VENSTER_REK = "tv_machine", "tv_locatie", "tv_bakken", "tv_rek"

pagina_kop("paginas/tv.py")
paneelvak = maak_paneelvak()

voorraad, _orders, _artikelen, omschrijvingen = pg.laad()
inhoud, ontbreekt = stelling_opslag.inhoud_per_locatie(omschrijvingen)
if ontbreekt:
    st.warning("Niet alles kon worden gelezen; die plekken worden leeg getoond.")
breed = gietwerk_opslag.breed()
merken = pg.merken_van_bakken(inhoud, voorraad)
toestand = pg.toestand_van_machines()
NU = dt.datetime.now(dt.timezone.utc)


def machine_venster(naam):
    st.markdown(f"**{naam}**")
    plaats = ROBOTS[naam][0] if naam in ROBOTS else MACHINES[naam][0]
    st.caption(f"Robot {plaats}" if naam in ROBOTS
               else (f"Bewerkingsplaats {plaats}" if plaats else "Geen bewerkingsplaats"))
    pg.order_kaartjes(naam, toestand, omschrijvingen)


def plek_venster(code):
    info = plek_info(code)
    items = inhoud.get(info["code"]) or []
    st.markdown(f"### {info['code']}")
    st.caption(info["titel"])
    if not items:
        st.write("Deze plek is leeg.")
        return
    regels = []
    for i, item in enumerate(items, 1):
        tekst = item_titel(item)
        tekst += f" ({item['omschrijving']})" if item.get("omschrijving") else ""
        duur = plek_orders.duur_tekst(item.get("bijgewerkt"), NU)
        regels.append(f"{i}. **{SOORTEN[soort_van(item)]}:** {tekst}" + (f" · staat er {duur}" if duur else ""))
    st.markdown("\n".join(regels))


def bakken_venster(groep):
    st.markdown(f"**{BAK_GROEPEN[groep][0]}**")
    codes = bakken_van_groep(groep, breed)
    gekozen = klikbare_tekening(
        bakken_groot(codes, inhoud, st.session_state.get("tv_bak"), set(),
                     lambda b: plek_orders.duur_tekst(b.get("bijgewerkt"), NU), merken),
        key=f"tv_bakken_{groep}",
    )
    if gekozen and gekozen.startswith("loc:") and gekozen[4:] in codes:
        st.session_state["tv_bak"] = gekozen[4:]
        st.rerun(scope="fragment")  # kaart meteen rood omranden
    code = st.session_state.get("tv_bak")
    if code not in codes:
        st.caption("Tik op een plek voor meer details.")
        return
    st.divider()
    plek_venster(code)


def rek_venster(rek):
    st.markdown(f"**Stelling {rek}**")
    st.caption(f"{telling([rek], inhoud)}. Tik op een plek om te zien wat er ligt.")
    gekozen = klikbare_tekening(vooraanzicht(rek, inhoud, set()), key=f"tv_rek_{rek}")
    if gekozen and gekozen.startswith("loc:") and plek_info(gekozen[4:]):
        st.session_state["tv_vak"] = gekozen[4:]
        st.rerun(scope="fragment")
    code = st.session_state.get("tv_vak")
    if code and code.startswith(f"{rek}-"):
        st.divider()
        plek_venster(code)


# ---------- Plattegrond ----------

st.html(ruimte_css("tv_vak_plattegrond"))  # ruimte vrijhouden: de pagina groeit niet in stappen
with st.container(key="tv_vak_plattegrond"):
    gekozen = klikbare_tekening(bovenaanzicht(inhoud, set(), breed, toestand, merken), key="tv_boven")
st.caption(
    f"Bijgewerkt om {dt.datetime.now().astimezone(ZoneInfo("Europe/Amsterdam")):%H:%M}. "
    "Lamp: groen = order gestart, oranje = gestopt, rood = storing, blauw = onderhoud, grijs = niets gestart. "
    "Rand om een bak: ! = achterstand, 1 rood, 2 oranje, 3 geel = prio."
)
soort, _, waarde = (gekozen or "").partition(":")
if soort == "rek" and waarde in REKKEN:
    st.session_state.pop("tv_vak", None)
    open_venster(VENSTER_REK, rek=waarde)
elif soort == "machine" and (waarde in MACHINES or waarde in ROBOTS):
    open_venster(VENSTER_MACHINE, naam=waarde)
elif soort == "loc" and plek_info(waarde):
    open_venster(VENSTER_LOCATIE, code=waarde)
elif soort == "bakken" and waarde in BAK_GROEPEN:
    st.session_state.pop("tv_bak", None)
    open_venster(VENSTER_BAKKEN, groep=waarde)

VENSTERS = {
    VENSTER_MACHINE: ("Machine", machine_venster, "medium"),
    VENSTER_LOCATIE: ("Locatie", plek_venster, "medium"),
    VENSTER_BAKKEN: ("Bakken en pallets", bakken_venster, "large"),
    VENSTER_REK: ("Stelling", rek_venster, "large"),
}
if open_nu := venster_van_pagina(set(VENSTERS)):
    titel, functie, grootte = VENSTERS[open_nu[0]]
    toon_venster(paneelvak, titel, functie, *open_nu[1].values(), width=grootte)
else:
    paneel_gesloten()


# ---------- Zelf verversen ----------

st.session_state["tv_geladen"] = time.time()


@st.fragment(run_every=VERVERS_SECONDEN)
def ververs():
    # De hele pagina opnieuw (niet alleen dit stukje): dan wordt ook de inlog op tijd ververst
    # (app.py), anders is een tv die blijft aanstaan na een uur uitgelogd.
    if time.time() - st.session_state["tv_geladen"] >= VERVERS_SECONDEN - 10:
        st.rerun(scope="app")


ververs()
