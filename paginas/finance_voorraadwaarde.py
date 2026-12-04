import pandas as pd
import streamlit as st

from utils.opmaak import euro, getal_nl
from utils.finance_opslag import bewaar_finance, datum_tekst, laad_finance, laad_planning
from utils.voorraadwaarde import (
    controles,
    filter_artikelen,
    lees_tekst,
    lees_voorraadrapport,
    met_waarde,
    samenvatting_per_groep,
)
from utils.menu import pagina_kop

OPSLAG_NAAM = "voorraadrapport"
ROOD = "#D0323A"

# Financiële gegevens: alleen voor de afgesproken e-mailadressen (zie app.py)
if not st.session_state.get("heeft_finance_toegang"):
    st.error("Je hebt geen toegang tot deze pagina.")
    st.stop()

pagina_kop("paginas/finance_voorraadwaarde.py")

# ---------------- Rapport inlezen ----------------
with st.expander("📥 Voorraadrapport uit Bemet inlezen"):
    st.caption(
        "Kies het voorraadrapport uit Bemet (txt), bijvoorbeeld LM_MAT.txt. "
        "Nodig zijn de kolommen Artikel nummer, Voorraad en Kostprijs."
    )
    bestand = st.file_uploader("Voorraadrapport (txt)", type=["txt"])
    if bestand is not None:
        try:
            nieuw = lees_voorraadrapport(lees_tekst(bestand.getvalue()))
            st.success(f"{len(nieuw)} artikelen gelezen uit {bestand.name}.")
            if st.button("💾 Opslaan als voorraadrapport", type="primary"):
                try:
                    bewaar_finance(OPSLAG_NAAM, nieuw)
                    st.success("Opgeslagen.")
                    st.rerun()
                except Exception as e:
                    st.error(
                        f"Opslaan mislukt: {e}. Is de tabel finance_gegevens al aangemaakt "
                        "(sql/finance_gegevens.sql)?"
                    )
        except ValueError as e:
            st.error(str(e))

# ---------------- Welke gegevens gebruiken ----------------
# 1. Het voorraadrapport dat in deze app is opgeslagen
# 2. Anders: de LM_MAT-import (Beheer)
artikelen, bijgewerkt, _ = laad_finance(OPSLAG_NAAM)
bron = "voorraadrapport (Finance)"
if not artikelen:
    artikelen, bijgewerkt = laad_planning("voorraad")
    bron = "LM_MAT-import (Beheer)"

if not artikelen:
    st.info("Nog geen voorraad gevonden. Lees hierboven een voorraadrapport uit Bemet in.")
    st.stop()

st.caption(f"Bron: {bron} · bijgewerkt: {datum_tekst(bijgewerkt) or 'onbekend'}")

# ---------------- Filters ----------------
negatief_meetellen = st.toggle("Negatieve voorraad meetellen", value=False)
alle = met_waarde(artikelen, negatief_meetellen)
groepen = sorted({a["groep"] for a in alle})

groep_kolom, zoek_kolom = st.columns([2, 1])
with groep_kolom:
    gekozen_groepen = st.multiselect(
        "Artikelgroep (begin van het artikelnummer, bijv. F, P, S, M)",
        groepen,
        placeholder="Alle artikelgroepen",
    )
with zoek_kolom:
    zoek = st.text_input("Zoeken op artikelnummer of omschrijving")
alleen_met_voorraad = st.checkbox("Alleen artikelen met voorraad", value=True)

selectie = filter_artikelen(alle, gekozen_groepen, zoek, alleen_met_voorraad)

# ---------------- Tegels ----------------
totaal = sum(a["waarde"] for a in selectie)
controle = controles(selectie)
k1, k2, k3 = st.columns(3)
k1.metric("Voorraadwaarde", euro(totaal, 0))
k2.metric("Aantal artikelen", getal_nl(len(selectie)))
k3.metric("Voorraad zonder kostprijs", getal_nl(controle["zonder_kostprijs"]))
if controle["negatief"]:
    st.caption(
        f"⚠️ {controle['negatief']} artikel(en) met negatieve voorraad"
        + (" (tellen mee)." if negatief_meetellen else " (tellen als 0).")
    )

# ---------------- Per artikelgroep ----------------
st.subheader("Per artikelgroep")
per_groep = pd.DataFrame(samenvatting_per_groep(selectie))
if not per_groep.empty:
    grafiek_kolom, tabel_kolom = st.columns([3, 2])
    with grafiek_kolom:
        st.bar_chart(per_groep, x="groep", y="waarde", color=ROOD, x_label="", y_label="€")
    with tabel_kolom:
        st.dataframe(
            per_groep.rename(
                columns={
                    "groep": "Groep",
                    "aantal": "Artikelen",
                    "waarde": "Waarde",
                    "aandeel": "Aandeel",
                }
            ),
            hide_index=True,
            width="stretch",
            column_config={
                "Waarde": st.column_config.NumberColumn(format="€ %.0f"),
                "Aandeel": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

# ---------------- Per artikel ----------------
st.subheader("Per artikel")
if selectie:
    tabel = pd.DataFrame(selectie)[
        ["artikelnummer", "omschrijving", "groep", "voorraad", "kostprijs", "waarde"]
    ].sort_values("waarde", ascending=False)
    tabel.columns = ["Artikelnummer", "Omschrijving", "Groep", "Voorraad", "Kostprijs", "Waarde"]
    st.dataframe(
        tabel,
        hide_index=True,
        width="stretch",
        column_config={
            "Artikelnummer": st.column_config.TextColumn(pinned=True),
            "Voorraad": st.column_config.NumberColumn(format="%.0f"),
            "Kostprijs": st.column_config.NumberColumn(format="€ %.4f"),
            "Waarde": st.column_config.NumberColumn(format="€ %.2f"),
        },
    )
    st.download_button(
        "⬇️ Download als CSV (Excel)",
        tabel.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="voorraadwaarde.csv",
        mime="text/csv",
    )
else:
    st.info("Geen artikelen gevonden met deze filters.")
