import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, ColumnsAutoSizeMode, GridOptionsBuilder, GridUpdateMode, JsCode
from st_keyup import st_keyup

from components.artikel_details import artikel_details
from utils.opslag import laad_gegevens
from utils.status import status_per_artikel
from utils.tabel_stijl import PIL_STATUS, TABEL_CSS, pil_renderer
from utils.orderhistorie import artikelen_geproduceerd_dit_jaar
from utils.voorraad_filter import (
    FILTERS, GEEN_TESTFILTER, TEST_FILTERS, filter_test, filter_voorraad,
)
from utils.menu import pagina_kop

RIJ_HOOGTE = 40  # hoger, zodat een regel op telefoon en tablet goed aan te tikken is

if "voorraad_teller" not in st.session_state:
    st.session_state.voorraad_teller = 0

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

# Zoekbalk, filter en testfilter naast elkaar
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

tabel = filter_voorraad(tabel, keuze)
if test_keuze != GEEN_TESTFILTER:
    # Orderhistorie alleen ophalen als dat filter gekozen is
    gemaakt = (
        artikelen_geproduceerd_dit_jaar()
        if test_keuze == "Voorraad zonder beweging" else None
    )
    tabel = filter_test(tabel, test_keuze, gemaakt)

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
weergave["artikelnummer"] = weergave["artikelnummer"].astype(str)

# ---------------- Tabel (AgGrid) ----------------
HEEL_GETAL = JsCode(
    "function(p) { return p.value == null ? '' : Math.round(p.value).toLocaleString('nl-NL'); }"
)
EURO = JsCode(
    "function(p) { return p.value == null ? '' : '€ ' + p.value.toFixed(4).replace('.', ','); }"
)

opties = GridOptionsBuilder.from_dataframe(weergave)
opties.configure_default_column(
    sortable=True, resizable=True, filter=False, suppressSizeToFit=True
)
opties.configure_selection("single", use_checkbox=False)
# Artikelnummer staat vast links: blijft zichtbaar als je opzij schuift
opties.configure_column(
    "artikelnummer",
    header_name="Artikelnummer",
    width=160,
    minWidth=160,
    pinned="left",
    cellStyle={"color": "#1a4fa3", "textDecoration": "underline", "fontWeight": "500"},
)
opties.configure_column(
    "omschrijving",
    header_name="Omschrijving",
    flex=1,
    minWidth=240,
    suppressSizeToFit=False,
)
opties.configure_column(
    "status", header_name="Status", width=165, minWidth=165,
    cellRenderer=pil_renderer(PIL_STATUS),
)
opties.configure_column(
    "voorraad", header_name="Voorraad", width=105, minWidth=105,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "reserveringen", header_name="Reserveringen", width=125, minWidth=125,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "beschikbaar", header_name="Beschikbaar", width=115, minWidth=115,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "minimum", header_name="Min. voorraad", width=125, minWidth=125,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "kostprijs", header_name="Kostprijs", width=115, minWidth=115,
    type=["numericColumn"], valueFormatter=EURO,
)
opties.configure_grid_options(
    rowStyle={"cursor": "pointer"},
    suppressCellFocus=True,
    rowHeight=RIJ_HOOGTE,
    alwaysShowHorizontalScroll=True,
    # Kolommen staan vast: niet te verslepen of weg te slepen
    suppressMovableColumns=True,
    suppressDragLeaveHidesColumns=True,
)

antwoord = AgGrid(
    weergave,
    gridOptions=opties.build(),
    height=600,
    update_mode=GridUpdateMode.SELECTION_CHANGED,
    columns_auto_size_mode=ColumnsAutoSizeMode.NO_AUTOSIZE,
    fit_columns_on_grid_load=False,
    allow_unsafe_jscode=True,
    theme="streamlit",
    custom_css=TABEL_CSS,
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