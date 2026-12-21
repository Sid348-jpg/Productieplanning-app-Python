import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from components.artikel_details import artikel_details
from utils.opslag import laad_gegevens
from utils.status import status_per_artikel
from utils import kaart_stijl as ks
from utils import voorraad_kaarten as vk
from utils.orderhistorie import artikelen_geproduceerd_dit_jaar
from utils.voorraad_filter import (
    FILTERS, GEEN_TESTFILTER, TEST_FILTERS, UITBESTEED_FILTERS, filter_test, filter_voorraad,
)
from utils.uitbesteding import uitbesteed_per_artikel, uitbesteed_per_order
from utils.menu import pagina_kop

ks.pagina_stijl()
pagina_kop("paginas/voorraad.py")

data, bijgewerkt = laad_gegevens("voorraad")

if not data:
    st.info("Er is nog geen voorraad geïmporteerd.")
    st.stop()

# Datum laatst bijgewerkt in Nederlandse notatie
try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(
        f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}  ·  "
        "Tik op een artikel om de productieorders te zien."
    )
except Exception:
    st.caption(f"Laatst bijgewerkt: {bijgewerkt}")

tabel = pd.DataFrame(data)
totaal = len(tabel)

# Getallen als getallen behandelen
for kolom in ["voorraad", "reserveringen", "minimum", "kostprijs"]:
    if kolom in tabel.columns:
        tabel[kolom] = pd.to_numeric(tabel[kolom], errors="coerce").fillna(0)

tabel["beschikbaar"] = tabel["voorraad"] - tabel["reserveringen"]

# Status uit de productieplanning
statussen = status_per_artikel()
tabel["status"] = (
    tabel["artikelnummer"].astype(str).str.strip().map(statussen).fillna("")
)

# Zoekbalk, filter en testfilter naast elkaar
with st.container(key="ks_kaart_voorraad_zoek"):
    zoek_kolom, filter_kolom, test_kolom = st.columns([2, 1, 1])
with zoek_kolom:
    zoekterm = st_keyup(
        "Zoeken",
        placeholder="Zoek op artikelnummer of omschrijving",
        debounce=300,
        key="zoek_voorraad",
    )
with filter_kolom:
    keuze = st.selectbox("Filter", FILTERS)
with test_kolom:
    # Proef: verkoop probeert deze filters; de fijne gaan daarna naar het gewone filter
    test_keuze = st.selectbox(
        "Testfilter (proef)", TEST_FILTERS,
        help="Proeffilters voor verkoop. Werkt samen met het gewone filter.",
    )

if zoekterm:
    zoek = zoekterm.lower()
    tabel = tabel[
        tabel["artikelnummer"].astype(str).str.lower().str.contains(zoek, regex=False)
        | tabel["omschrijving"].astype(str).str.lower().str.contains(zoek, regex=False)
    ]

uitbesteed = None
if keuze in UITBESTEED_FILTERS:
    # Uitbesteding alleen ophalen als dat filter gekozen is
    orders, _ = laad_gegevens("orders")
    uitbesteed = uitbesteed_per_artikel(orders, uitbesteed_per_order())
tabel = filter_voorraad(tabel, keuze, uitbesteed)
if test_keuze != GEEN_TESTFILTER:
    # Orderhistorie alleen ophalen als dat filter gekozen is
    gemaakt = (
        artikelen_geproduceerd_dit_jaar()
        if test_keuze == "Voorraad zonder beweging" else None
    )
    tabel = filter_test(tabel, test_keuze, gemaakt)

st.caption(f"{len(tabel)} van {totaal} artikelen")

if tabel.empty:
    st.info("Geen artikelen gevonden met deze filters.")
    st.stop()

# Per artikel een tegel; tik erop voor het venster met de productieorders.
# 30 per keer, "Toon meer" voor de volgende 30 (blijft staan tot de filters veranderen).
filter_sleutel = (zoekterm, keuze, test_keuze)
if st.session_state.get("voorraad_filters") != filter_sleutel:
    st.session_state.voorraad_filters = filter_sleutel
    st.session_state.voorraad_tonen = vk.PER_KEER
aantal_tonen = min(st.session_state.voorraad_tonen, len(tabel))

gekozen = None
with st.container(key="ks_kaart_m_voorraad"):
    for i, rij in enumerate(tabel.head(aantal_tonen).to_dict("records")):
        if ks.klik_tegel(f"vr_{i}", vk.artikel_tegel(rij)):
            gekozen = rij
if aantal_tonen < len(tabel):
    if st.button(f"Toon meer ({len(tabel) - aantal_tonen} over)", key="voorraad_meer"):
        st.session_state.voorraad_tonen += vk.PER_KEER
        st.rerun()

# Tik op een tegel: venster met de productieorders van dat artikel
if gekozen:
    artikel_details(str(gekozen["artikelnummer"]), gekozen["omschrijving"])
