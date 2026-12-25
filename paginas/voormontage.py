import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from utils import kaart_stijl as ks
from utils import voormontage as vm
from utils import voormontage_opslag as opslag
from utils.menu import pagina_kop

ks.pagina_stijl()
pagina_kop("paginas/voormontage.py")

mag_boeken = st.session_state.get("mag_assemblage", False)


@st.dialog("Boeken")
def boek_venster(artikelnummer):
    product = opslag.actueel(artikelnummer)
    st.markdown(f"### {artikelnummer}")
    st.caption(f"{product['omschrijving']} · nu {product['voorraad']} op voorraad")
    soort = st.segmented_control("Wat", list(vm.SOORTEN), format_func=vm.SOORTEN.get,
                                 default=vm.GEBOUWD, key="vm_soort")
    if soort is None:
        return
    aantal = st.number_input("Aantal dat er nu ligt" if soort == vm.TELLING else "Aantal",
                             min_value=0, value=None, step=1, key="vm_aantal")
    datum = None
    if soort == vm.GEBOUWD:
        datum = st.date_input("Productiedatum (mag leeg)", value=None, format="DD-MM-YYYY", key="vm_datum")
    if not st.button("Opslaan", type="primary", width="stretch", key="vm_opslaan"):
        return
    if aantal is None:
        st.error("Vul een aantal in.")
        return
    try:
        verschil = vm.mutatie_aantal(soort, aantal, product["voorraad"])
    except ValueError as fout:
        st.error(str(fout))
        return
    try:
        opslag.boek(artikelnummer, verschil, soort, datum)
    except Exception as fout:
        st.error(f"Niet opgeslagen: {fout}")
        return
    nieuw = product["voorraad"] + verschil
    st.session_state.vm_gelukt = f"{artikelnummer}: nu {nieuw} op voorraad."
    if vm.melding_nodig(product, nieuw):
        try:
            vm.stuur_melding(st.secrets, product, nieuw, st.session_state.get("gebruiker"))
        except Exception as fout:
            st.session_state.vm_fout = f"Wel opgeslagen, maar {fout}"
    st.rerun()


@st.fragment
def voorraad_overzicht(producten):
    zoek = st.text_input("Zoeken", placeholder="Artikelnummer of omschrijving").lower()
    alleen_tekort = st.toggle("Alleen onder minimum")
    gekozen = [
        p for p in producten
        if zoek in f"{p['artikelnummer']} {p['omschrijving']}".lower()
        and (not alleen_tekort or vm.onder_minimum(p))
    ]
    if not gekozen:
        st.info("Geen artikelen.")
    for p in gekozen:
        with st.container(border=True, key=f"ks_kaart_vm_{p['artikelnummer']}"):
            tekst, aantal, knop = st.columns([4, 2, 1], vertical_alignment="center")
            details = [p["omschrijving"]]
            if p.get("laatste_productiedatum"):
                datum = dt.date.fromisoformat(p["laatste_productiedatum"])
                details.append(f"laatste productiedatum {datum:%d-%m-%Y}")
            tekst.markdown(f"**{p['artikelnummer']}**")
            tekst.caption(" · ".join(d for d in details if d) or " ")
            minimum = f" (minimum {p['minimum']})" if p["minimum"] else ""
            kleur = "red" if vm.onder_minimum(p) else "green"
            aantal.markdown(f":{kleur}-badge[{p['voorraad']} op voorraad]{minimum}")
            if mag_boeken and knop.button("Boeken", key=f"vm_boek_{p['artikelnummer']}", width="stretch"):
                boek_venster(p["artikelnummer"])


def historie():
    mutaties = opslag.laad_mutaties()
    if not mutaties:
        st.info(f"Geen boekingen in de laatste {vm.WEKEN_HISTORIE} weken.")
        return
    _kopjes, rijen = vm.gebouwd_per_week(mutaties)
    if rijen:
        st.subheader("Gebouwd per week")
        st.dataframe(pd.DataFrame(rijen), hide_index=True, width="stretch")
    st.subheader("Boekingen")
    st.dataframe(pd.DataFrame(vm.historie_regels(mutaties)), hide_index=True, width="stretch")


def artikelen(producten):
    with st.form("vm_nieuw", clear_on_submit=True):
        st.subheader("Artikel toevoegen")
        nummer = st.text_input("Artikelnummer")
        omschrijving = st.text_input("Omschrijving")
        voorraad = st.number_input("Aantal dat er nu ligt", min_value=0, step=1)
        minimum = st.number_input("Minimum (0 = geen)", min_value=0, step=1)
        melding = st.checkbox("Pushmelding als de voorraad onder het minimum komt")
        if st.form_submit_button("Toevoegen", type="primary"):
            nummer = vm.schoon_artikel(nummer)
            if not nummer:
                st.error("Vul een artikelnummer in.")
            elif any(p["artikelnummer"] == nummer for p in producten):
                st.error(f"{nummer} staat er al (kijk ook bij de uitgezette artikelen).")
            else:
                try:
                    opslag.voeg_artikel_toe(nummer, omschrijving.strip(), minimum, melding)
                    if voorraad:
                        opslag.boek(nummer, voorraad, vm.TELLING)
                except Exception as fout:
                    st.error(f"Niet opgeslagen: {fout}")
                else:
                    st.session_state.vm_gelukt = f"{nummer} toegevoegd."
                    st.rerun()

    if not producten:
        return
    st.subheader("Artikel wijzigen")
    per_nummer = {p["artikelnummer"]: p for p in producten}
    nummer = st.selectbox("Artikel", list(per_nummer), index=None, placeholder="Kies een artikel")
    if nummer is None:
        return
    p = per_nummer[nummer]
    with st.form(f"vm_wijzig_{nummer}"):
        omschrijving = st.text_input("Omschrijving", value=p["omschrijving"])
        minimum = st.number_input("Minimum (0 = geen)", min_value=0, step=1, value=p["minimum"])
        melding = st.checkbox("Pushmelding als de voorraad onder het minimum komt", value=p["melding"])
        actief = st.checkbox("In gebruik (uit = niet meer in de lijst)", value=p["actief"])
        if st.form_submit_button("Bewaren", type="primary"):
            try:
                opslag.wijzig_artikel(nummer, {"omschrijving": omschrijving.strip(), "minimum": int(minimum),
                                               "melding": melding, "actief": actief})
            except Exception as fout:
                st.error(f"Niet opgeslagen: {fout}")
            else:
                st.session_state.vm_gelukt = f"{nummer} bewaard."
                st.rerun()


producten = opslag.laad_voorraad()
if producten is None:
    st.info("De voormontage is nog niet ingericht (sql/2026-12-voormontage.sql).")
    st.stop()

if "vm_gelukt" in st.session_state:
    st.success(st.session_state.pop("vm_gelukt"))
if "vm_fout" in st.session_state:
    st.warning(st.session_state.pop("vm_fout"))

namen = ["Voorraad", "Historie"] + (["Artikelen"] if mag_boeken else [])
tabs = st.tabs(namen)
with tabs[0]:
    voorraad_overzicht([p for p in producten if p["actief"]])
with tabs[1]:
    historie()
if mag_boeken:
    with tabs[2]:
        artikelen(producten)
