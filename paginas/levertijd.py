# Pagina Levertijd berekenen: stelt per te produceren order (Bemet) een haalbare leverdatum voor.
# Er verandert niets in Bemet en niets in de planning; alleen de maximale WIP wordt bewaard.
import datetime as dt
import time

import streamlit as st

from utils import kaart_stijl as ks
from utils import levertijd, levertijd_gegevens
from utils import levertijd_kaarten as lk
from utils.levertijd_excel import maak_excel
from utils.levertijd_inlezen import FormaatOnbekend, lees_orders
from utils.menu import pagina_kop
from utils.opslag import ONTHOUDEN, data_versie

PAGINA = "paginas/levertijd.py"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Alleen de beheerder en wie de pagina toegewezen kreeg (app.py zet zichtbare_paginas)
is_beheerder = bool(st.session_state.get("is_beheerder"))
if not is_beheerder and PAGINA not in (st.session_state.get("zichtbare_paginas") or set()):
    st.error("Je hebt geen toegang tot deze pagina. Vraag de beheerder om de pagina aan je toe te wijzen.")
    st.stop()

ks.pagina_stijl()
st.html(lk.CSS)
pagina_kop("paginas/levertijd.py")


def wis_voorstel():
    """Ander of geen bestand gekozen: het vorige voorstel hoort daar niet meer bij."""
    st.session_state.pop("lt_orders", None)
    st.session_state.pop("lt_resultaat", None)


def bereken(orders, overig=()):
    """Rekent met de planning van nu en onthoudt de uitkomst en de Excel in deze sessie."""
    with st.spinner("Levertijden berekenen..."):
        uitkomst = levertijd.bereken(orders, levertijd_gegevens.verzamel())
    st.session_state.lt_resultaat = {
        "uitkomst": uitkomst,
        "excel": maak_excel(uitkomst, overig) if orders or overig else None,
        "sleutel": sleutel_nu(),
    }


def sleutel_nu():
    """Zonder orders volgt de pagina de planning: opnieuw na een wijziging en elk kwartier."""
    return data_versie(), dt.date.today(), int(time.time() // ONTHOUDEN)


# ---------------- Bestand ----------------
melding = st.session_state.pop("lt_melding", None)
with st.container(key="ks_kaart_lt_bestand"):
    kolom_bestand, kolom_knop = st.columns([4, 1], vertical_alignment="center")
    bestand = kolom_bestand.file_uploader(
        "Te produceren orders uit Bemet", key="lt_bestand", on_change=wis_voorstel)
    rekenen = kolom_knop.button(
        "Bereken levertijden", type="primary", key="lt_bereken", disabled=bestand is None, width="stretch")
    plek_regel = st.empty()

fout_tekst = None
try:
    if rekenen and bestand is not None:
        wis_voorstel()
        try:
            orders = lees_orders(bestand)
        except FormaatOnbekend as fout:
            st.info(str(fout), icon=":material/info:")
        else:
            # Wat niet door de verspaning gaat komt in een eigen tab en telt niet mee in de berekening
            overig = [o for o in orders if o.get("verspaning") is False]
            orders = [o for o in orders if o.get("verspaning") is not False]
            orders = levertijd_gegevens.vul_stappen(orders)
            bereken(orders, overig)
            st.session_state.lt_orders = {"naam": bestand.name, "orders": orders, "overig": overig}

    gekozen = st.session_state.get("lt_orders")
    resultaat = st.session_state.get("lt_resultaat")
    # Met orders blijft het voorstel staan tot er opnieuw gerekend wordt; downloaden rekent dus niet
    if resultaat is None or (gekozen is None and resultaat["sleutel"] != sleutel_nu()):
        bereken(*((gekozen["orders"], gekozen["overig"]) if gekozen else ([],)))
        resultaat = st.session_state.lt_resultaat
except Exception as fout:
    fout_tekst = str(fout)
if fout_tekst is not None:
    st.error(f"Berekenen mislukt: {fout_tekst}")
    st.stop()

uitkomst = resultaat["uitkomst"]
vandaag = lk.datum(uitkomst["vandaag"])
if gekozen:
    aantal = len(gekozen["orders"]) + len(gekozen["overig"])
    plek_regel.text(
        f"{gekozen['naam']}: {aantal} order{'' if aantal == 1 else 's'} gelezen · "
        f"{lk.uren(lk.machine_uren(gekozen['orders']))} machine-uren · planning van {vandaag}")
else:
    plek_regel.text(f"Nog geen orders berekend. Hieronder staat de huidige planning van {vandaag}.")

if melding:
    st.success(melding, icon=":material/check_circle:")

# ---------------- Uitkomst ----------------
for tekst in uitkomst.get("waarschuwingen") or []:
    st.warning(tekst, icon=":material/warning:")
if gekozen and resultaat["sleutel"][:2] != sleutel_nu()[:2]:
    st.info("De planning is gewijzigd na deze berekening. Klik op Bereken levertijden voor nieuwe datums.",
            icon=":material/info:")
st.html(lk.tegels_html(uitkomst))
overig = gekozen["overig"] if gekozen else []
if overig:
    tab_voorstel, tab_overig = st.tabs(
        [f"Voorstel per order ({len(uitkomst['orders'])})", f"Niet via verspaning ({len(overig)})"])
    tab_overig.html(lk.overig_html(overig, uitkomst["vandaag"]))
else:
    tab_voorstel = st
if uitkomst["orders"]:
    tab_voorstel.html(lk.voorstel_html(uitkomst))
elif overig:
    tab_voorstel.caption("Geen orders voor de verspaning in dit bestand.")
st.html(lk.onder_html(uitkomst))


@st.fragment
def wip_instelling(huidig, huidig_vertanden):
    """Maximale WIP instellen; alleen het veld ververst, pas na opslaan de hele pagina."""
    with st.container(key="ks_kaart_lt_wip"):
        st.html("<div class='lt-h' role='heading' aria-level='2'>Maximale WIP instellen</div>"
                "<div class='lt-sub'>Alleen voor de beheerder. Een order start eerder of later als er anders meer orders "
                "op de vloer zijn dan dit aantal. Vertanden telt de gestarte orders die nog vertand moeten worden. "
                "Leeg = geen grens.</div>")
        kolom_veld, kolom_vertanden, kolom_knop = st.columns([2, 2, 1], vertical_alignment="bottom")
        waarde = kolom_veld.number_input(
            "Hele hal (orders)", min_value=1, step=1, value=huidig,
            placeholder="geen grens", key="lt_wip_max")
        vertanden = kolom_vertanden.number_input(
            "Vertanden (orders)", min_value=1, step=1, value=huidig_vertanden,
            placeholder="geen grens", key="lt_wip_vertanden")
        if kolom_knop.button("Opslaan", key="lt_wip_opslaan", width="stretch"):
            try:
                levertijd_gegevens.bewaar_wip_max(
                    *(int(w) if w is not None else None for w in (waarde, vertanden)))
            except Exception as fout:
                st.error(f"Opslaan mislukt: {fout}")
                return
            st.session_state.lt_melding = (
                "Maximale WIP opgeslagen: hele hal "
                + (f"{int(waarde)} orders" if waarde is not None else "geen grens") + ", Vertanden "
                + (f"{int(vertanden)} orders" if vertanden is not None else "geen grens") + ".")
            st.session_state.pop("lt_resultaat", None)  # het voorstel opnieuw berekenen
            st.rerun()


if resultaat["excel"]:
    with st.container(key="lt_onder"):
        kolom_knop, kolom_tekst = st.columns([1, 3], vertical_alignment="center")
    kolom_knop.download_button(
        "Download voorstel (Excel)", resultaat["excel"], type="primary", key="lt_download", mime=XLSX,
        file_name=f"voorstel_levertijden_{uitkomst['vandaag']:%Y-%m-%d}.xlsx", width="stretch")
    kolom_tekst.caption("Er verandert niets in Bemet: de planner beslist en voert de datum zelf in.")

if is_beheerder:
    wip_instelling(uitkomst.get("wip_max"), uitkomst.get("wip_vertanden_max"))
