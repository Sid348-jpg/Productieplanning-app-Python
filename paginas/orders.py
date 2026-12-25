import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from components.orders_volgen import orders_volgen
from utils.opslag import laad_gegevens
from utils.status import STATUS_VOLGORDE, status_per_order
from utils import kaart_stijl as ks
from utils import orders_kaarten as ok
from utils.menu import pagina_kop
from utils.importeren import basis_productienummer
from utils.uitbesteding import uitbesteed_per_order, uitbesteed_tekst

ks.pagina_stijl()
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

# Uitbesteed werk (harderij, verzinken) dat nog niet terug is
uitbesteed = uitbesteed_per_order()
tabel["uitbesteed"] = [
    uitbesteed_tekst(uitbesteed.get(basis_productienummer(nr)), artikelnummer=art)
    for nr, art in zip(tabel["ordernummer"], tabel["artikelnummer"])
]

# Tellers bovenaan (alle orders, zonder filters)
vandaag = pd.Timestamp.today().normalize()
st.html(ok.tellers_html(ok.tellingen(tabel, vandaag)))

orders_volgen(data)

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
    tabel = tabel[tabel["leverdatum"] < vandaag]

tabel = tabel.sort_values("leverdatum")

st.caption(f"{len(tabel)} van {totaal_orders} orders")

if tabel.empty:
    st.info("Geen orders gevonden met deze filters.")
    st.stop()

# Per groep (verstreken, deze week, later) een kaart met een tegel per order
tabel["groep"] = tabel["leverdatum"].map(lambda d: ok.lever_groep(d, vandaag))
week_nummer = vandaag.isocalendar()[1]
for groep in ok.GROEPEN:
    regels = tabel[tabel["groep"] == groep]
    if not regels.empty:
        st.html(ok.groep_kaart(groep, regels, week_nummer))
