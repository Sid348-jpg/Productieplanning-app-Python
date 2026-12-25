# Blok "Orders volgen" op de pagina Productieorders.
import streamlit as st

from components.volg_uitleg import volg_uitleg
from utils import volg_opslag
from utils.volg_melding import VERSPANING, per_order


def _opslaan(gevolgd):
    gekozen = set(st.session_state.volg_orders)
    try:
        for sleutel in gekozen - gevolgd:
            volg_opslag.zet_volgen(VERSPANING, sleutel, True)
        for sleutel in gevolgd - gekozen:
            volg_opslag.zet_volgen(VERSPANING, sleutel, False)
    except Exception as fout:
        st.session_state.volg_fout = f"Niet opgeslagen: {fout}"


@st.fragment
def orders_volgen(orders):
    """orders: de regels uit de import (OI_INPRO)."""
    gevolgd = volg_opslag.laad_gevolgd(VERSPANING)
    if gevolgd is None:
        return
    keuzes = per_order(orders, "ordernummer")

    def naam(sleutel):
        omschrijving = keuzes.get(sleutel, {}).get("omschrijving") or ""
        return " · ".join(d for d in (*sleutel, omschrijving) if d)

    st.session_state.volg_orders = sorted(gevolgd)
    st.multiselect("Orders die ik volg", sorted(set(keuzes) | gevolgd), format_func=naam,
                   placeholder="Zoek op ordernummer, artikel of omschrijving", key="volg_orders",
                   on_change=_opslaan, args=(gevolgd,))
    if "volg_fout" in st.session_state:
        st.error(st.session_state.pop("volg_fout"))
    volg_uitleg()
