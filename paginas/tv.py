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
from utils import gietwerk_opslag, plek_orders, stelling_opslag, tv_planning
from utils import kaart_stijl as ks
from utils import plattegrond_gegevens as pg
from utils.menu import pagina_kop
from utils.planning_kaarten import LAMP_UITLEG
from utils.plattegrond_tekening import bovenaanzicht, ruimte_css
from utils.stelling_indeling import (
    BAK_GROEPEN, MACHINES, REKKEN, ROBOTS, SOORTEN, bakken_van_groep, item_titel, plek_info, soort_van,
)
from utils.stelling_tekening import bakken_groot, telling, vooraanzicht

VERVERS_SECONDEN = 300
VENSTER_MACHINE, VENSTER_LOCATIE, VENSTER_BAKKEN, VENSTER_REK = "tv_machine", "tv_locatie", "tv_bakken", "tv_rek"
VENSTER_ORDER = "tv_order"

ks.pagina_stijl()
pagina_kop("paginas/tv.py")
paneelvak = maak_paneelvak()

voorraad, _orders, _artikelen, omschrijvingen = pg.laad()
inhoud, ontbreekt = stelling_opslag.inhoud_per_locatie(omschrijvingen)
if ontbreekt:
    st.warning("Niet alles kon worden gelezen; die plekken worden leeg getoond.")
breed = gietwerk_opslag.breed()
merken, achterstand = pg.merken_van_bakken(inhoud, voorraad)
toestand = pg.toestand_van_machines()
NU = dt.datetime.now(dt.timezone.utc)


def order_gegevens(order, artikel):
    """Wie de order gestart en gestopt heeft, en de voorraad van het artikel."""
    st.markdown(f"### {artikel or 'Onbekend artikel'}")
    st.caption(" · ".join(t for t in (omschrijvingen.get(artikel, ""), f"order {order}") if t))
    st.markdown("**Invoer in de app**")
    starts = tv_planning.starts_van_order(order)
    if not starts:
        st.write("Deze order is nog niet gestart.")
    for s in starts:
        st.html(ks.TEGEL_CSS + "<div class='ks-tegel'>"
                f"<div class='ks-art'>{ks.e(s['machine'])}</div>"
                f"<div class='ks-sub'>Gestart door <b>{ks.e(s['operator'])}</b> op {ks.e(s['gestart'])}<br>"
                + (f"Gestopt op {ks.e(s['gestopt'])}" if s["gestopt"] else "Loopt nog")
                + (f" · {s['gemaakt']} stuks gemaakt" if s["gemaakt"] is not None else "")
                + "</div></div>")
    st.markdown("**Voorraad**")
    rij = _artikelen.get(artikel)
    if not rij:
        st.write("Geen voorraadgegevens van dit artikel.")
        return
    voorraad_nu, gereserveerd = _getal(rij.get("voorraad")), _getal(rij.get("reserveringen"))
    for kolom, (naam, waarde) in zip(st.columns(4), (
        ("Voorraad", voorraad_nu), ("Gereserveerd", gereserveerd),
        ("Beschikbaar", voorraad_nu - gereserveerd), ("Minimum", _getal(rij.get("minimum"))),
    )):
        kolom.metric(naam, ks.getal(waarde, 0))


def _getal(waarde):
    try:
        return float(waarde or 0)
    except (TypeError, ValueError):
        return 0.0


def machine_venster(naam):
    st.markdown(f"**{naam}**")
    if gekozen_order := st.session_state.get("tv_gekozen"):
        if st.button("Terug naar de planning", icon=":material/arrow_back:", key="tv_terug"):
            st.session_state.pop("tv_gekozen")
            st.rerun(scope="fragment")
        order_gegevens(*gekozen_order)
        return
    plaats = ROBOTS[naam][0] if naam in ROBOTS else MACHINES[naam][0]
    st.caption(f"Robot {plaats}" if naam in ROBOTS
               else (f"Bewerkingsplaats {plaats}" if plaats else "Geen bewerkingsplaats"))
    regels = [] if naam in ROBOTS or not MACHINES[naam][0] else tv_planning.planning_van_machine(plaats)
    if not regels:  # robot of niets gepland: de lamp en de order op de machine
        pg.order_kaartjes(naam, toestand, omschrijvingen)
        if naam not in ROBOTS and MACHINES[naam][0]:
            st.write("Er staat niets gepland op deze machine.")
        return
    if stand := toestand.get(naam):
        st.caption(LAMP_UITLEG[stand["lamp"]].capitalize())
    st.markdown("**Planning**")
    st.caption("Tik op een order voor de invoer en de voorraad.")
    for i, regel in enumerate(regels):
        if ks.klik_tegel(f"tv_{i}", regel["tegel"]):
            st.session_state["tv_gekozen"] = (regel["order"], regel["artikel"])
            st.rerun(scope="fragment")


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
                     lambda b: plek_orders.duur_tekst(b.get("bijgewerkt"), NU), merken, achterstand),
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
    gekozen = klikbare_tekening(bovenaanzicht(inhoud, set(), breed, toestand, merken, kaart_apart=True), key="tv_boven")
st.caption(
    f"Bijgewerkt om {dt.datetime.now().astimezone(ZoneInfo("Europe/Amsterdam")):%H:%M}. "
    "Lamp: groen = order gestart, donkerblauw = gestopt, rood = storing, blauw = onderhoud, grijs = niets gestart. "
    "Rand om een bak: !1, !2, ... = achterstand (!1 eerst pakken), 1 rood, 2 oranje, 3 geel = prio."
)
soort, _, waarde = (gekozen or "").partition(":")
if soort == "rek" and waarde in REKKEN:
    st.session_state.pop("tv_vak", None)
    open_venster(VENSTER_REK, rek=waarde)
elif soort == "order" and (naam_nr := waarde.rpartition(":"))[0] in toestand:
    orders_nu = toestand[naam_nr[0]]["orders"]
    if naam_nr[2].isdigit() and int(naam_nr[2]) < len(orders_nu):
        order, artikel = orders_nu[int(naam_nr[2])]
        open_venster(VENSTER_ORDER, order=order, artikel=artikel)
elif soort == "machine" and (waarde in MACHINES or waarde in ROBOTS):
    st.session_state.pop("tv_gekozen", None)
    open_venster(VENSTER_MACHINE, machine=waarde)
elif soort == "loc" and plek_info(waarde):
    open_venster(VENSTER_LOCATIE, code=waarde)
elif soort == "bakken" and waarde in BAK_GROEPEN:
    st.session_state.pop("tv_bak", None)
    open_venster(VENSTER_BAKKEN, groep=waarde)

VENSTERS = {
    VENSTER_MACHINE: ("Machine", machine_venster, "large"),
    VENSTER_ORDER: ("Order", order_gegevens, "medium"),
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
