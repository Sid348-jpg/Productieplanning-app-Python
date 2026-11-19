import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from utils.opslag import laad_gegevens
from utils.status import status_per_artikel

st.title("Voorraad")

data, bijgewerkt = laad_gegevens("voorraad")

if not data:
    st.info("Er is nog geen voorraad geïmporteerd.")
    st.stop()

# Datum laatst bijgewerkt in Nederlandse notatie
try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}")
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

# Zoekbalk en filter naast elkaar
zoek_kolom, filter_kolom = st.columns([2, 1])
with zoek_kolom:
    zoekterm = st_keyup(
        "Zoeken",
        placeholder="Zoek op artikelnummer of omschrijving",
        debounce=300,
        key="zoek_voorraad",
    )
with filter_kolom:
    keuze = st.selectbox(
        "Filter",
        [
            "Alle artikelen",
            "Alleen artikelen in de planning",
            "Voorraad onder minimum",
            "Meer gereserveerd dan voorraad",
        ],
    )

if zoekterm:
    zoek = zoekterm.lower()
    tabel = tabel[
        tabel["artikelnummer"].astype(str).str.lower().str.contains(zoek, regex=False)
        | tabel["omschrijving"].astype(str).str.lower().str.contains(zoek, regex=False)
    ]

if keuze == "Alleen artikelen in de planning":
    tabel = tabel[tabel["status"] != ""]
elif keuze == "Voorraad onder minimum":
    tabel = tabel[tabel["voorraad"] < tabel["minimum"]]
elif keuze == "Meer gereserveerd dan voorraad":
    tabel = tabel[tabel["beschikbaar"] < 0]

st.write(f"{len(tabel)} van {totaal} artikelen")

kolommen = [
    "artikelnummer",
    "omschrijving",
    "status",
    "voorraad",
    "reserveringen",
    "beschikbaar",
    "minimum",
    "kostprijs",
]

st.dataframe(
    tabel[kolommen],
    width="stretch",
    height=600,
    hide_index=True,
    column_config={
        "artikelnummer": st.column_config.TextColumn("Artikelnummer"),
        "omschrijving": st.column_config.TextColumn("Omschrijving"),
        "status": st.column_config.TextColumn("Status"),
        "voorraad": st.column_config.NumberColumn("Voorraad", format="%d"),
        "reserveringen": st.column_config.NumberColumn("Reserveringen", format="%d"),
        "beschikbaar": st.column_config.NumberColumn("Beschikbaar", format="%d"),
        "minimum": st.column_config.NumberColumn("Min. voorraad", format="%d"),
        "kostprijs": st.column_config.NumberColumn("Kostprijs", format="€ %.4f"),
    },
)