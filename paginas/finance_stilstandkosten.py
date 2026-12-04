import datetime as dt

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, GROEP_NAMEN, groep_van, volgorde_van
from utils.opmaak import euro, getal_nl
from utils.finance_opslag import laad_finance, laad_tabel
from utils.stilstand import (
    AMS,
    SOORTEN,
    TARIEF_KEUZES,
    met_kosten,
    per_maand,
    per_plaats,
    periode_start,
    stilstand_regels,
)
from utils.tarief import tarieven_uit_opslag
from utils.vrije_dagen import laad_vrije_dagen
from utils.menu import pagina_kop

ROOD = "#D0323A"  # storing (ongepland)
BLAUW_GRIJS = "#6B7280"  # onderhoud (gepland); geen blauw als hoofdkleur
PERIODES = ["Dit jaar", "Deze maand", "Laatste 12 maanden", "Alles"]

# Financiële gegevens: alleen voor de afgesproken e-mailadressen (zie app.py)
if not st.session_state.get("heeft_finance_toegang"):
    st.error("Je hebt geen toegang tot deze pagina.")
    st.stop()

pagina_kop("paginas/finance_stilstandkosten.py")
st.caption(
    "Wat stilstand door storingen en onderhoud kost: werkuren stilstand × tarief per uur "
    "van de machine. De meldingen komen uit de pagina Storingen."
)

nu = dt.datetime.now(AMS).replace(tzinfo=None)

# ---------------- Gegevens ophalen ----------------
meldingen, fout = laad_tabel("storingen")
if fout:
    st.error(f"De storingen zijn niet te lezen: {fout}")
    st.stop()
vrije_dagen = laad_vrije_dagen()

opgeslagen, _, _ = laad_finance("machine_tarieven")
info = {b["plaats"]: b for b in BEWERKINGSPLAATSEN}
uitkomsten = tarieven_uit_opslag(opgeslagen, info)

# ---------------- Filters ----------------
periode_kolom, tarief_kolom = st.columns(2)
with periode_kolom:
    periode = st.selectbox("Periode", PERIODES)
with tarief_kolom:
    tarief_keuze = st.selectbox(
        "Tarief per uur", list(TARIEF_KEUZES), format_func=lambda k: TARIEF_KEUZES[k]
    )
groep_opties = ["alle"] + list(GROEP_NAMEN)
gekozen_groep = st.selectbox(
    "Machinegroep",
    groep_opties,
    format_func=lambda g: "Alle groepen" if g == "alle" else f"{g} - {GROEP_NAMEN[g]}",
)

vanaf = periode_start(periode, nu)
tarieven = {plaats: u[tarief_keuze] for plaats, u in uitkomsten.items()}
regels = met_kosten(stilstand_regels(meldingen, nu, vanaf, vrije_dagen), tarieven)
if gekozen_groep != "alle":
    regels = [r for r in regels if groep_van(r["plaats"]) == gekozen_groep]
regels = [r for r in regels if r["uren"] > 0]

if not regels:
    st.info("Geen stilstand in werktijd gevonden in deze periode.")
    st.stop()

# ---------------- Tegels ----------------
def som(soort, veld):
    return sum(r[veld] * (r["aandeel"] if veld == "uren" else 1)
               for r in regels if r["soort"] == soort and r[veld] is not None)


k1, k2, k3 = st.columns(3)
k1.metric("Totale stilstandkosten", euro(som("Storing", "kosten") + som("Onderhoud", "kosten"), 0))
with k2:
    st.metric("Storing (ongepland)", euro(som("Storing", "kosten"), 0))
    st.caption(f"{getal_nl(som('Storing', 'uren'), 1)} werkuren stilstand")
with k3:
    st.metric("Onderhoud (gepland)", euro(som("Onderhoud", "kosten"), 0))
    st.caption(f"{getal_nl(som('Onderhoud', 'uren'), 1)} werkuren stilstand")

zonder_tarief = sorted({r["plaats"] for r in regels if r["kosten"] is None})
if zonder_tarief:
    st.warning(
        "Geen uurtarief ingevuld voor: " + ", ".join(zonder_tarief)
        + ". Deze stilstand telt nog niet mee in de kosten "
        "(vul ze in op de pagina Machine-uurtarief)."
    )
if any(r["open"] for r in regels):
    st.caption("Meldingen zonder eindtijd tellen tot nu.")

# ---------------- Per maand ----------------
st.subheader("Per maand")
maanden = pd.DataFrame(per_maand(regels, nu, vanaf, vrije_dagen))
if not maanden.empty:
    maanden["soort"] = maanden["soort"].map({"Storing": "Storing", "Onderhoud": "Onderhoud"})
    tabel = maanden.pivot_table(
        index="maand", columns="soort", values="kosten", aggfunc="sum", fill_value=0
    )
    kolommen = [k for k in ("Storing", "Onderhoud") if k in tabel.columns]
    kleuren = [ROOD if k == "Storing" else BLAUW_GRIJS for k in kolommen]
    st.bar_chart(tabel[kolommen], color=kleuren, x_label="", y_label="€")

# ---------------- Per bewerkingsplaats ----------------
st.subheader("Per bewerkingsplaats")
plaatsen = per_plaats(regels)
st.dataframe(
    pd.DataFrame(
        [
            {
                "Plaats": r["plaats"],
                "Omschrijving": info.get(r["plaats"], {}).get("omschrijving", ""),
                "Tarief per uur": tarieven.get(r["plaats"]),
                "Storing (uren)": r["Storing_uren"],
                "Storing (kosten)": r["Storing_kosten"],
                "Onderhoud (uren)": r["Onderhoud_uren"],
                "Onderhoud (kosten)": r["Onderhoud_kosten"],
                "Totaal": r["totaal_kosten"],
            }
            for r in sorted(plaatsen, key=lambda r: (-r["totaal_kosten"], volgorde_van(r["plaats"])))
        ]
    ),
    hide_index=True,
    width="stretch",
    column_config={
        "Plaats": st.column_config.TextColumn(pinned=True),
        "Tarief per uur": st.column_config.NumberColumn(format="€ %.2f"),
        "Storing (uren)": st.column_config.NumberColumn(format="%.1f"),
        "Storing (kosten)": st.column_config.NumberColumn(format="€ %.0f"),
        "Onderhoud (uren)": st.column_config.NumberColumn(format="%.1f"),
        "Onderhoud (kosten)": st.column_config.NumberColumn(format="€ %.0f"),
        "Totaal": st.column_config.NumberColumn(format="€ %.0f"),
    },
)

# ---------------- Per melding ----------------
st.subheader("Per melding")
gekozen_soorten = st.multiselect(
    "Soort", list(SOORTEN), default=list(SOORTEN), format_func=lambda s: SOORTEN[s]
)
st.dataframe(
    pd.DataFrame(
        [
            {
                "Start": r["start"].strftime("%d-%m-%Y %H:%M"),
                "Eind": r["eind"].strftime("%d-%m-%Y %H:%M") if r["eind"] else "nog open",
                "Plaats": r["plaats"],
                "Machine": r["machine"] if r["aandeel"] < 1 else "",
                "Soort": r["soort"],
                "Oorzaak": r["oorzaak"],
                "Werkuren": r["uren"] * r["aandeel"],
                "Kosten": r["kosten"],
            }
            for r in sorted(regels, key=lambda r: -(r["kosten"] or 0))
            if r["soort"] in gekozen_soorten
        ]
    ),
    hide_index=True,
    width="stretch",
    column_config={
        "Werkuren": st.column_config.NumberColumn(format="%.1f"),
        "Kosten": st.column_config.NumberColumn(format="€ %.0f"),
    },
)
