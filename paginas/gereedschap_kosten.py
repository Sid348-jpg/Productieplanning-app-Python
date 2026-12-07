import pandas as pd
import streamlit as st

from utils.gereedschap_kosten import kosten_per_order, kosten_per_stuk, prijzen_van
from utils.gereedschap_kosten_opslag import (
    bewaar_prijzen,
    laad_artikelen,
    laad_boekingen,
    laad_prijzen,
)
from utils.menu import pagina_kop
from utils.opmaak import euro, getal_nl
from utils.opslag import laad_gegevens

# Bedragen: alleen de afgesproken e-mailadressen (zie app.py en sql/2026-12-gereedschap-kosten.sql)
if not st.session_state.get("heeft_kosten_toegang"):
    st.error("Je hebt geen toegang tot deze pagina.")
    st.stop()

pagina_kop("paginas/gereedschap_kosten.py")

try:
    artikelen = laad_artikelen()
    boekingen = laad_boekingen()
    prijzen = prijzen_van(laad_prijzen())
except Exception as fout:
    st.error(f"De gegevens zijn niet te lezen (is de SQL al uitgevoerd?): {fout}")
    st.stop()

orders, _ = laad_gegevens("orders")
order_info = {str(o["ordernummer"]).strip(): o for o in orders or []}

tab_orders, tab_prijzen = st.tabs(["Kosten per order", "Prijslijst"])

# ---------------- Kosten per order ----------------
with tab_orders:
    per_order = kosten_per_order(boekingen, prijzen)
    if not per_order:
        st.info("Er is nog geen gereedschap op een order geboekt.")
    else:
        regels = []
        for nummer, k in per_order.items():
            o = order_info.get(nummer, {})
            gereed = pd.to_numeric(
                pd.Series([str(o.get("productiestatus", ""))]).str.extract(r"(\d+)\s*van")[0],
                errors="coerce",
            ).iloc[0]
            gereed = None if pd.isna(gereed) else float(gereed)
            regels.append({
                "Order": nummer,
                "Artikel": o.get("artikelnummer", ""),
                "Omschrijving": o.get("omschrijving", "(order niet meer open)"),
                "Stuks gereedschap": k["stuks"],
                "Kosten": k["kosten"],
                "Gereed": gereed,
                "Per gemaakt stuk": kosten_per_stuk(k["kosten"], gereed),
                "Zonder prijs": ", ".join(sorted(k["zonder_prijs"])),
            })
        tabel = pd.DataFrame(regels).sort_values("Kosten", ascending=False)

        k1, k2 = st.columns(2)
        k1.metric("Totale gereedschapskosten", euro(tabel["Kosten"].sum(), 0))
        k2.metric("Orders met gereedschap", getal_nl(len(tabel)))

        zonder = sorted({c for k in per_order.values() for c in k["zonder_prijs"]})
        if zonder:
            st.warning(
                "Geen prijs ingevuld voor: " + ", ".join(zonder)
                + ". Dit telt nog niet mee in de kosten (vul de prijs in op het tabblad Prijslijst)."
            )

        st.dataframe(
            tabel, hide_index=True, width="stretch",
            column_config={
                "Order": st.column_config.TextColumn(pinned=True),
                "Stuks gereedschap": st.column_config.NumberColumn(format="%d"),
                "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
                "Gereed": st.column_config.NumberColumn(format="%d"),
                "Per gemaakt stuk": st.column_config.NumberColumn(format="€ %.2f"),
            },
        )

        st.subheader("Boekingen van één order")
        gekozen = st.selectbox("Order", tabel["Order"].tolist(), index=None,
                               placeholder="Kies een order", key="gk_order")
        if gekozen:
            st.dataframe(
                pd.DataFrame([
                    {
                        "Datum": str(b["geboekt_op"])[:10],
                        "Gereedschap": b["code"],
                        "Aantal": b["aantal"],
                        "Prijs per stuk": prijzen.get(str(b["code"])),
                        "Kosten": (prijzen[str(b["code"])] * float(b["aantal"]))
                        if str(b["code"]) in prijzen else None,
                        "Geboekt door": b["geboekt_door"],
                    }
                    for b in boekingen if str(b["ordernummer"]) == gekozen
                ]),
                hide_index=True, width="stretch",
                column_config={
                    "Aantal": st.column_config.NumberColumn(format="%d"),
                    "Prijs per stuk": st.column_config.NumberColumn(format="€ %.2f"),
                    "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
                },
            )

# ---------------- Prijslijst ----------------
with tab_prijzen:
    mag_wijzigen = bool(st.session_state.get("is_beheerder"))
    st.caption(
        "Prijs per stuk (excl. btw). Alleen de beheerder past prijzen aan."
        if not mag_wijzigen else
        "Prijs per stuk (excl. btw). Leeg laten = geen prijs; die kosten tellen dan niet mee."
    )
    if not artikelen:
        st.info("Er is nog geen gereedschap in de lijst; het komt erbij zodra iemand het boekt.")
    else:
        tabel = pd.DataFrame([
            {"Code": a["code"], "Omschrijving": a.get("omschrijving") or "",
             "Prijs per stuk": prijzen.get(str(a["code"]))}
            for a in artikelen
        ])
        bewerkt = st.data_editor(
            tabel, hide_index=True, width="stretch", key="gk_prijzen",
            disabled=["Code", "Omschrijving"] if mag_wijzigen else True,
            column_config={
                "Prijs per stuk": st.column_config.NumberColumn(format="€ %.2f", min_value=0.0),
            },
        )
        if mag_wijzigen and st.button("Prijzen opslaan", type="primary"):
            nieuw = {
                r["Code"]: (None if pd.isna(r["Prijs per stuk"]) else float(r["Prijs per stuk"]))
                for _, r in bewerkt.iterrows()
            }
            bewaar_prijzen({c: p for c, p in nieuw.items() if p != prijzen.get(c)})
            st.success("Prijzen opgeslagen.")
            st.rerun()
