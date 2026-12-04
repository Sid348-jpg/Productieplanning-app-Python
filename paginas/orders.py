import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, ColumnsAutoSizeMode, GridOptionsBuilder, GridUpdateMode, JsCode
from st_keyup import st_keyup

from utils.opslag import laad_gegevens
from utils.status import STATUS_VOLGORDE, status_per_order
from utils.tabel_stijl import TABEL_CSS
from utils.menu import pagina_kop

RIJ_HOOGTE = 40  # hoger, zodat een regel op telefoon en tablet goed leesbaar is

pagina_kop("paginas/orders.py")

data, bijgewerkt = laad_gegevens("orders")

if not data:
    st.info("Er zijn nog geen orders geïmporteerd.")
    st.stop()

# Datum laatst bijgewerkt in Nederlandse notatie
try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}")
except Exception:
    st.caption(f"Laatst bijgewerkt: {bijgewerkt}")

tabel = pd.DataFrame(data)
totaal_orders = len(tabel)

# Getallen en datums goed zetten
tabel["aantal"] = pd.to_numeric(tabel["aantal"], errors="coerce").fillna(0)
tabel["leverdatum"] = pd.to_datetime(tabel["leverdatum"], errors="coerce")

# Productiestatus "800 van 6178 gereed" splitsen in Gereed en Totaal
delen = tabel["productiestatus"].astype(str).str.extract(r"(\d+)\s*van\s*(\d+)")
tabel["gereed"] = pd.to_numeric(delen[0], errors="coerce").fillna(0)
tabel["totaal"] = pd.to_numeric(delen[1], errors="coerce").fillna(0)

# Voortgang in procenten
tabel["voortgang"] = 0.0
heeft_totaal = tabel["totaal"] > 0
tabel.loc[heeft_totaal, "voortgang"] = (
    tabel.loc[heeft_totaal, "gereed"] / tabel.loc[heeft_totaal, "totaal"] * 100
).clip(0, 100)

# Status uit de productieplanning
statussen = status_per_order()
tabel["planstatus"] = (
    tabel["ordernummer"].astype(str).str.strip().map(statussen).fillna("")
)

# Zoekbalk en filters naast elkaar
zoek_kolom, status_kolom, filter_kolom = st.columns([2, 1, 1])
with zoek_kolom:
    zoekterm = st_keyup(
        "Zoeken",
        placeholder="Zoek op artikelnummer, ordernummer of omschrijving",
        debounce=300,
        key="zoek_orders",
    )
with status_kolom:
    gekozen_status = st.selectbox(
        "Status",
        ["Alle statussen"] + STATUS_VOLGORDE + ["Niet in de planning"],
    )
with filter_kolom:
    keuze = st.selectbox("Filter", ["Alle orders", "Leverdatum verstreken"])

if zoekterm:
    zoek = zoekterm.lower()
    tabel = tabel[
        tabel["artikelnummer"].astype(str).str.lower().str.contains(zoek, regex=False)
        | tabel["ordernummer"].astype(str).str.lower().str.contains(zoek, regex=False)
        | tabel["omschrijving"].astype(str).str.lower().str.contains(zoek, regex=False)
    ]

if gekozen_status == "Niet in de planning":
    tabel = tabel[tabel["planstatus"] == ""]
elif gekozen_status != "Alle statussen":
    tabel = tabel[tabel["planstatus"] == gekozen_status]

if keuze == "Leverdatum verstreken":
    vandaag = pd.Timestamp.today().normalize()
    tabel = tabel[tabel["leverdatum"] < vandaag]

tabel = tabel.sort_values("leverdatum")

st.write(f"{len(tabel)} van {totaal_orders} orders")

if tabel.empty:
    st.info("Geen orders gevonden met deze filters.")
    st.stop()

# Gegevens voor de tabel
weergave = pd.DataFrame(
    {
        "artikelnummer": tabel["artikelnummer"].astype(str),
        "ordernummer": tabel["ordernummer"].astype(str),
        "omschrijving": tabel["omschrijving"].astype(str),
        "planstatus": tabel["planstatus"],
        "totaal": tabel["totaal"],
        "gereed": tabel["gereed"],
        "aantal": tabel["aantal"],
        "voortgang": tabel["voortgang"].round(0),
        # Datum als jjjj-mm-dd, zodat sorteren goed gaat; getoond als dd-mm-jjjj
        "leverdatum": tabel["leverdatum"].dt.strftime("%Y-%m-%d").fillna(""),
    }
).reset_index(drop=True)

# ---------------- Tabel (AgGrid) ----------------
HEEL_GETAL = JsCode(
    "function(p) { return p.value == null ? '' : Math.round(p.value).toLocaleString('nl-NL'); }"
)
DATUM = JsCode(
    "function(p) { if (!p.value) { return ''; } var d = p.value.split('-'); "
    "return d[2] + '-' + d[1] + '-' + d[0]; }"
)
VOORTGANG_BALK = JsCode(
    "function(p) { var v = p.value || 0; "
    "return '<div style=\"display:flex;align-items:center;gap:6px;height:100%;\">' + "
    "'<div style=\"flex:1;background:#e9e9ec;border-radius:4px;height:8px;\">' + "
    "'<div style=\"width:' + v + '%;background:#D0323A;height:8px;border-radius:4px;\"></div>' + "
    "'</div><span style=\"min-width:36px;text-align:right;\">' + Math.round(v) + '%</span></div>'; }"
)

opties = GridOptionsBuilder.from_dataframe(weergave)
opties.configure_default_column(
    sortable=True, resizable=True, filter=False, suppressSizeToFit=True
)
# Artikelnummer staat vast links: blijft zichtbaar als je opzij schuift
opties.configure_column(
    "artikelnummer",
    header_name="Artikelnummer",
    width=160,
    minWidth=160,
    pinned="left",
    cellStyle={"fontWeight": "500"},
)
opties.configure_column("ordernummer", header_name="Ordernummer", width=125, minWidth=125)
opties.configure_column(
    "omschrijving",
    header_name="Omschrijving",
    flex=1,
    minWidth=240,
    suppressSizeToFit=False,
)
opties.configure_column("planstatus", header_name="Status", width=140, minWidth=140)
opties.configure_column(
    "totaal", header_name="Totaal", width=95, minWidth=95,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "gereed", header_name="Gereed", width=95, minWidth=95,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "aantal", header_name="Te produceren", width=125, minWidth=125,
    type=["numericColumn"], valueFormatter=HEEL_GETAL,
)
opties.configure_column(
    "voortgang", header_name="Voortgang", width=160, minWidth=160,
    cellRenderer=VOORTGANG_BALK,
)
opties.configure_column(
    "leverdatum", header_name="Leverdatum", width=115, minWidth=115,
    valueFormatter=DATUM,
)
opties.configure_grid_options(
    suppressCellFocus=True,
    rowHeight=RIJ_HOOGTE,
    alwaysShowHorizontalScroll=True,
)

AgGrid(
    weergave,
    gridOptions=opties.build(),
    height=600,
    update_mode=GridUpdateMode.NO_UPDATE,
    columns_auto_size_mode=ColumnsAutoSizeMode.NO_AUTOSIZE,
    fit_columns_on_grid_load=False,
    allow_unsafe_jscode=True,
    theme="streamlit",
    custom_css=TABEL_CSS,
    key="orders_grid",
)