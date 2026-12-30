"""
Aantal gemaakt invullen voor de orders die door een storing of onderhoud gestopt worden.

Zelfde vraag als bij Order stoppen (niet gereed), zodat duidelijk is hoeveel er nog
gemaakt moet worden als de order op een andere machine verdergaat. Gebruikt door
Storingen & onderhoud en door Wekelijks onderhoud (bij rood).
"""
import streamlit as st

from components.order_actie import _eerder_gemaakt
from utils.hervatten import run_machine
from utils.orders_stoppen import te_stoppen_runs
from utils.status import AANTAL_SOORTEN, aantal_deze_keer


def vraag_aantallen(supabase, plaats, machine, start, eind, sleutel):
    """
    Toont per order die gestopt gaat worden de vraag hoeveel er gemaakt is.
    Geeft (aantallen, foutmelding): aantallen = {run-id: stuks bij deze stop};
    zolang er iets ontbreekt is er een foutmelding (dan niet opslaan).
    """
    try:
        runs = te_stoppen_runs(supabase, plaats, machine, start, eind)
    except Exception as fout:
        return {}, f"De lopende orders konden niet opgehaald worden: {fout}"
    if not runs:
        return {}, None

    st.markdown("**Lopende orders: hoeveel is er gemaakt?**")
    st.caption("Deze orders worden gestopt. Daarna kun je ze op een andere machine verder laten lopen.")
    aantallen = {}
    fout = None
    for run in runs:
        order = str(run.get("productieordernr") or "").strip()
        eerder = _eerder_gemaakt(order, run.get("bewerkingsplaats"))
        with st.container(border=True):
            st.markdown(f"**Order {order}** · {run_machine(run)}")
            if eerder:
                st.caption(f"Bij eerdere stops van deze bewerking al gemeld: {eerder} stuks.")
            soort = st.radio(
                "Wat vul je in?", AANTAL_SOORTEN, index=None, key=f"{sleutel}_soort_{run['id']}"
            )
            ingevuld = st.number_input(
                "Aantal stuks (0 mag ook)",
                min_value=0,
                step=1,
                value=None,
                placeholder="Bijv. 120",
                key=f"{sleutel}_aantal_{run['id']}",
            )
        if soort is None:
            aantal, fout_order = None, "Kies wat je invult: het totaal of alleen deze keer."
        else:
            aantal, fout_order = aantal_deze_keer(soort, ingevuld, eerder)
        if fout_order:
            fout = fout or f"Order {order}: {fout_order}"
        else:
            aantallen[run["id"]] = aantal
    return aantallen, fout
