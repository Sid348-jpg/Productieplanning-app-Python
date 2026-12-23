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

if not orders:
    st.info("Er is nog geen assemblageplanning geïmporteerd (Gegevensbeheer).")
    st.stop()

try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}")
except Exception:
    st.caption(f"Laatst bijgewerkt: {bijgewerkt}")


def tegel(o, te_laat):
    leverdatum = dt.date.fromisoformat(o["leverdatum"]).strftime("%d-%m-%Y") if o["leverdatum"] else "-"
    chips = ks.chip(f"Aantal <b>{o['aantal']}</b>")
    if o["geproduceerd"]:
        chips += ks.chip(f"Gemaakt <b>{o['geproduceerd']}</b>")
    chips += ks.chip(f"Levering {leverdatum}", "rood" if te_laat else "")
    chips += ks.chip(ks.e(o["klant"])) + ks.chip(f"order {ks.e(o['productienummer'])}")
    return (
        f"<div class='ks-tegel' style='border-left-color:{ks.ROOD if te_laat else ks.GRIJS}'>"
        f"<div class='ks-tegelkop'><div><div class='ks-art'>{ks.e(o['artikelnummer'])}</div>"
        f"<div class='ks-sub'>{ks.e(o['omschrijving'])}</div></div></div>"
        f"<div class='ks-chips'>{chips}</div></div>"
    )


@st.fragment
def planning():
    with st.container(key="ks_kaart_assemblage_zoek"):
        zoek_kolom, groep_kolom = st.columns([2, 1])
    with zoek_kolom:
        zoek = st.text_input("Zoeken", placeholder="Artikel, omschrijving, klant of ordernummer")
    with groep_kolom:
        groepen = sorted({assemblage.productgroep(o["artikelnummer"]) for o in orders})
        groep = st.selectbox("Productgroep", ["Alle"] + groepen)

    zichtbaar = [
        o for o in orders
        if (groep == "Alle" or assemblage.productgroep(o["artikelnummer"]) == groep)
        and (not zoek or zoek.lower() in " ".join(
            (o["artikelnummer"], o["omschrijving"], o["klant"], o["productienummer"])
        ).lower())
    ]
    st.caption(f"{len(zichtbaar)} van {len(orders)} orderregels")
    if not zichtbaar:
        st.info("Geen orders gevonden.")
        return

    vandaag = dt.datetime.now(ZoneInfo("Europe/Amsterdam")).date()
    for i, (titel, te_laat, lijst) in enumerate(assemblage.per_week(zichtbaar, vandaag)):
        stuks = sum(o["aantal"] for o in lijst)
        with st.expander(f"{titel} · {len(lijst)} orders · {stuks} stuks", expanded=i == 0):
            st.html(f"<div class='ks-kaart'>{''.join(tegel(o, te_laat) for o in lijst)}</div>")


planning()
