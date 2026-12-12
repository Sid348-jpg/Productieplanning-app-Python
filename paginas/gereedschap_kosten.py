import pandas as pd
import streamlit as st

from utils.gereedschap_kosten import (
    AFGEROND,
    INDELINGEN,
    OPEN,
    alle_orders,
    benchmarks_per_artikel,
    bewerking_tekst,
    kosten_per,
    kosten_per_order,
    artikel_sleutel,
)
from utils.gereedschap_berekening import kosten_per_stuk as test_kosten_per_stuk
from utils.gereedschap_opslag import laad_tests
from utils import kaart_stijl as ks
from utils.menu import pagina_kop
from utils.opmaak import euro, getal_nl
from utils.opslag import laad_gegevens
from utils.orderhistorie import afgeronde_orders

# Bedragen: alleen de afgesproken e-mailadressen (zie app.py)
if not st.session_state.get("heeft_kosten_toegang"):
    st.error("Je hebt geen toegang tot deze pagina.")
    st.stop()

ks.pagina_stijl()
pagina_kop("paginas/gereedschap_kosten.py")
st.caption(
    "Berekend uit de benchmarks van Gereedschap test: per artikel de kosten per stuk van de "
    "benchmarks (één per soort bewerking) bij elkaar, maal het aantal gemaakte stuks. "
    "Open orders en afgeronde orders (orderhistorie)."
)

try:
    tests = laad_tests()
except Exception as fout:
    st.error(f"De gereedschapstests zijn niet te lezen: {fout}")
    st.stop()

open_orders, _ = laad_gegevens("orders")
try:
    afgerond = afgeronde_orders()
except Exception:
    afgerond = []
    st.caption("De orderhistorie is niet te lezen; alleen open orders.")
orders = alle_orders(open_orders, afgerond)

# Welke orders: open, afgerond (eventueel per jaar van Productie gereed) of alles
with st.container(key="ks_kaart_gk_keuze"):
    k_soort, k_jaar = st.columns(2)
soort = k_soort.radio("Orders", ["Alles", OPEN, AFGEROND], horizontal=True, key="gk_soort")
jaren = sorted({o["gereed_op"][:4] for o in orders if o.get("gereed_op")}, reverse=True)
jaar = k_jaar.selectbox("Jaar afgerond", ["Alle jaren"] + jaren, key="gk_jaar",
                        disabled=soort == OPEN)
if soort != "Alles":
    orders = [o for o in orders if o["status_kosten"] == soort]
if jaar != "Alle jaren":  # het jaar geldt alleen voor afgeronde orders
    orders = [o for o in orders if o["status_kosten"] == OPEN or o["gereed_op"].startswith(jaar)]
per_order = kosten_per_order(orders, tests)

tab_orders, tab_indeling = st.tabs(["Kosten per order", "Per artikel, bewerking, machine, groep"])

# ---------------- Kosten per order ----------------
with tab_orders:
    if not per_order:
        st.info("Er zijn geen orders met deze keuze.")
    else:
        tabel = pd.DataFrame([
            {
                "Order": r["order"],
                "Status": r["status"],
                "Gereed op": r["gereed_op"],
                "Artikel": r["artikel"],
                "Omschrijving": r["omschrijving"],
                "Gereed": r["gereed"],
                "Benchmarks": r["benchmarks"],
                "Kosten per stuk": r["per_stuk"],
                "Kosten": r["kosten"],
                "Zonder kosten per stuk": ", ".join(r["onvolledig"]),
            }
            for r in per_order
        ]).sort_values("Kosten", ascending=False, na_position="last")

        met = tabel[tabel["Benchmarks"] > 0]
        k1, k2 = st.container(key="ks_kaart_gk_totaal").columns(2)
        k1.metric("Totale gereedschapskosten", euro(met["Kosten"].fillna(0).sum(), 0))
        k2.metric("Orders met een benchmark", f"{getal_nl(len(met))} van {getal_nl(len(tabel))}")

        onvolledig = met[met["Zonder kosten per stuk"] != ""]
        if not onvolledig.empty:
            st.warning(
                f"Bij {len(onvolledig)} order(s) heeft een benchmark geen kosten per stuk (prijs of "
                "standtijd ontbreekt in de test). Die bewerking telt nog niet mee."
            )

        st.container(key="ks_kaart_gk_orders").dataframe(
            met, hide_index=True, width="stretch",
            column_config={
                "Order": st.column_config.TextColumn(pinned=True),
                "Gereed": st.column_config.NumberColumn(format="%d"),
                "Benchmarks": st.column_config.NumberColumn(format="%d"),
                "Kosten per stuk": st.column_config.NumberColumn(format="€ %.3f"),
                "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
            },
        )

        zonder = tabel[tabel["Benchmarks"] == 0]
        if not zonder.empty:
            with st.expander(f"Orders zonder benchmark ({len(zonder)})"):
                st.caption("Voor deze artikelen is nog geen benchmark vastgelegd in Gereedschap test.")
                st.dataframe(
                    zonder[["Order", "Status", "Artikel", "Omschrijving", "Gereed"]],
                    hide_index=True, width="stretch",
                    column_config={"Gereed": st.column_config.NumberColumn(format="%d")},
                )

        een_order = st.container(key="ks_kaart_gk_een")
        een_order.subheader("Benchmarks van één order")
        gekozen = een_order.selectbox("Order", met["Order"].tolist(), index=None,
                               placeholder="Kies een order", key="gk_order")
        if gekozen:
            regel = next(r for r in per_order if r["order"] == gekozen)
            bms = benchmarks_per_artikel(tests).get(artikel_sleutel(regel["artikel"]), [])
            een_order.dataframe(
                pd.DataFrame([
                    {
                        "Bewerking": bewerking_tekst(t),
                        "Machine": t.get("bewerkingsplaats") or "",
                        "Leverancier": t.get("leverancier") or "",
                        "Gereedschap": t.get("gereedschap") or t.get("gereedschap_type") or "",
                        "Kosten per stuk": test_kosten_per_stuk(t),
                        "Kosten": (test_kosten_per_stuk(t) * regel["gereed"])
                        if test_kosten_per_stuk(t) is not None and regel["gereed"] is not None else None,
                    }
                    for t in bms
                ]),
                hide_index=True, width="stretch",
                column_config={
                    "Kosten per stuk": st.column_config.NumberColumn(format="€ %.3f"),
                    "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
                },
            )

# ---------------- Per artikel, bewerking, machine en machinegroep ----------------
with tab_indeling:
    vak = st.container(key="ks_kaart_gk_indeling")
    indeling = vak.radio("Kosten per", INDELINGEN, horizontal=True, key="gk_indeling")
    per = kosten_per(orders, tests, indeling)
    if not per:
        st.info("Er zijn geen orders met gemaakte stuks en een benchmark (met deze keuze).")
    else:
        vak.caption("Bewerking, machine en machinegroep komen uit de benchmark-test.")
        vak.dataframe(
            pd.DataFrame([
                {indeling: naam, "Orders": k["orders"], "Gemaakte stuks": k["stuks"], "Kosten": k["kosten"]}
                for naam, k in sorted(per.items(), key=lambda x: -x[1]["kosten"])
            ]),
            hide_index=True, width="stretch",
            column_config={
                indeling: st.column_config.TextColumn(pinned=True),
                "Orders": st.column_config.NumberColumn(format="%d"),
                "Gemaakte stuks": st.column_config.NumberColumn(format="%d"),
                "Kosten": st.column_config.NumberColumn(format="€ %.2f"),
            },
        )
