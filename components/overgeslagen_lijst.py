# Lijst met overgeslagen stappen (voor iedereen zichtbaar): tabblad op de PCE-pagina
# en de tegel op het Dashboard.
import datetime as dt
import html

import streamlit as st

from utils.controle import datum_tekst, overgeslagen_bevindingen, sinds_tekst
from utils.opslag import ONTHOUDEN, data_versie
from utils.pce import AMS

PERIODES = {"7 dagen": 7, "30 dagen": 30, "90 dagen": 90, "Alles": None}


def alle_overgeslagen():
    """Alle overgeslagen stappen, oudste eerst; 15 minuten onthouden
    (na een wijziging in de app direct opnieuw berekend)."""
    return _overgeslagen(data_versie())


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _overgeslagen(versie):
    return overgeslagen_bevindingen()


def binnen(bevindingen, dagen, nu=None):
    """Alleen de bevindingen van de laatste 'dagen' dagen (None = alles)."""
    if dagen is None:
        return list(bevindingen)
    nu = nu or dt.datetime.now(AMS).replace(tzinfo=None)
    grens = nu - dt.timedelta(days=dagen)
    return [b for b in bevindingen if b["sinds"] >= grens]


def lijst_html(bevindingen, nu):
    rijen = ""
    for x in reversed(bevindingen):  # nieuwste bovenaan
        rijen += (
            "<tr>"
            f"<td>{datum_tekst(x['sinds'])} ({sinds_tekst(x['sinds'], nu)} geleden)</td>"
            f"<td>{html.escape(x['nr'])}</td>"
            f"<td>{html.escape(x['artikel'])}</td>"
            f"<td style='color:#b00020; font-weight:bold'>{html.escape(x['plaats'])}</td>"
            f"<td>{html.escape(x['operator'])}</td>"
            f"<td>{html.escape(x['toelichting'])}</td>"
            "</tr>"
        )
    return (
        """
        <style>
        .ovs-wrap { max-height: 620px; overflow: auto; border: 1px solid #ddd; }
        .ovs { border-collapse: collapse; min-width: 760px; width: 100%; font-size: 14px; }
        .ovs th, .ovs td { border: 1px solid #ddd; padding: 6px 8px; text-align: left; }
        .ovs th { position: sticky; top: 0; background: #f6f7f9; z-index: 1; }
        </style>
        """
        "<div class='ovs-wrap'><table class='ovs'>"
        "<tr><th>Wanneer</th><th>Productieorder</th><th>Artikelnummer</th>"
        "<th>Overgeslagen stap</th><th>Operator</th><th>Toelichting</th></tr>"
        + rijen
        + "</table></div>"
    )


def toon_overgeslagen_tab():
    st.caption(
        "Stappen in machinegroep E (Overige, bijv. Wassen, Brootsen, Afpersen) die niet in de "
        "app zijn gestart, terwijl de order wel verder is gegaan: de volgende bewerking is "
        "gestart of gereedgemeld, of de order is in Bemet productie gereed gemeld."
    )
    try:
        with st.spinner("Controleren..."):
            alles = alle_overgeslagen()
    except Exception as fout:
        st.error(f"Laden mislukt: {fout}")
        return

    keuze = st.segmented_control(
        "Periode", list(PERIODES), default="30 dagen", key="ovs_periode"
    ) or "30 dagen"
    nu = dt.datetime.now(AMS).replace(tzinfo=None)
    zichtbaar = binnen(alles, PERIODES[keuze], nu)

    if not zichtbaar:
        st.success("Geen overgeslagen stappen in deze periode.")
        return

    operators = sorted({x["operator"] for x in zichtbaar if x["operator"]})
    gekozen = st.selectbox(
        "Operator", ["alle"] + operators,
        format_func=lambda o: "Alle operators" if o == "alle" else o,
        key="ovs_operator",
    )
    if gekozen != "alle":
        zichtbaar = [x for x in zichtbaar if x["operator"] == gekozen]

    st.markdown(f"**{len(zichtbaar)} overgeslagen stap(pen)**")
    st.html(lijst_html(zichtbaar, nu))
