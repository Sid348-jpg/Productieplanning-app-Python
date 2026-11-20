import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, JsCode
from st_keyup import st_keyup

from components.artikel_details import artikel_details
from utils.opslag import laad_gegevens
from utils.status import status_per_artikel

if "voorraad_teller" not in st.session_state:
    st.session_state.voorraad_teller = 0

st.title("Voorraad")

data, bijgewerkt = laad_gegevens("voorraad")

if not data:
    st.info("Er is nog geen voorraad geïmporteerd.")
    st.stop()

# Datum laatst bijgewerkt in Nederlandse notatie
try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(
        f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}  ·  "
        "Klik op een artikel om de productieorders te zien."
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
weergave = tabel[kolommen].reset_index(drop=True)

# ---------------- Tabel (AgGrid) ----------------
HEEL_GETAL = JsCode(
    "function(p) { return p.value == null ? '' : Math.round(p.value).toLocaleString('nl-NL'); }"
)
EURO = JsCode(
    "function(p) { return p.value == null ? '' : '€ ' + p.value.toFixed(4).replace('.', ','); }"
)

opties = GridOptionsBuilder.from_dataframe(weergave)
opties.configure_default_column(sortable=True, resizable=True, filter=False)
opties.configure_selection("single", use_checkbox=False)
opties.configure_column(
    "artikelnummer",
    header_name="Artikelnummer",
    pinned="left",
    cellStyle={"color": "#1a4fa3", "textDecoration": "underline", "fontWeight": "500"},
)
opties.configure_column("omschrijving", header_name="Omschrijving", flex=2)
opties.configure_column("status", header_name="Status")
opties.configure_column("voorraad", header_name="Voorraad", type=["numericColumn"], valueFormatter=HEEL_GETAL)
opties.configure_column("reserveringen", header_name="Reserveringen", type=["numericColumn"], valueFormatter=HEEL_GETAL)
opties.configure_column("beschikbaar", header_name="Beschikbaar", type=["numericColumn"], valueFormatter=HEEL_GETAL)
opties.configure_column("minimum", header_name="Min. voorraad", type=["numericColumn"], valueFormatter=HEEL_GETAL)
opties.configure_column("kostprijs", header_name="Kostprijs", type=["numericColumn"], valueFormatter=EURO)
opties.configure_grid_options(rowStyle={"cursor": "pointer"}, suppressCellFocus=True)

antwoord = AgGrid(
    weergave,
    gridOptions=opties.build(),
    height=600,
    update_mode=GridUpdateMode.SELECTION_CHANGED,
    allow_unsafe_jscode=True,
    theme="streamlit",
    key=f"voorraad_grid_{st.session_state.voorraad_teller}",
)


def gekozen_regel(selectie):
    """De aangeklikte regel als woordenboek (of None)."""
    if selectie is None:
        return None
    if isinstance(selectie, pd.DataFrame):
        return None if selectie.empty else selectie.iloc[0].to_dict()
    if isinstance(selectie, list) and selectie:
        return selectie[0]
    return None


# Klik op een regel: venster met de productieorders van dat artikel
regel = gekozen_regel(antwoord.selected_rows)
if regel:
    st.session_state.voorraad_teller += 1
    artikel_details(regel["artikelnummer"], regel["omschrijving"])