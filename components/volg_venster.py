# "Volg deze order": het vinkje in het venster van de productieplanning en van de assemblageplanning.
import streamlit as st

from components.volg_uitleg import volg_uitleg
from utils import volg_opslag
from utils.importeren import basis_productienummer
from utils.opslag import laad_gegevens
from utils.volg_melding import ASSEMBLAGE, VERSPANING, per_order


def _opslaan(bron, sleutel, vak):
    try:
        volg_opslag.zet_volgen(bron, sleutel, st.session_state[vak])
    except Exception as fout:
        st.session_state.volg_fout = f"Niet opgeslagen: {fout}"


def volg_vinkje(bron, productienummer, artikelnummer):
    """Vinkje met uitleg; niets als de tabel er (nog) niet is."""
    gevolgd = volg_opslag.laad_gevolgd(bron)
    if gevolgd is None:
        return
    nummer = str(productienummer).strip()
    if bron == VERSPANING:
        nummer = basis_productienummer(nummer)
    sleutel = (nummer, str(artikelnummer).strip())
    # Alleen open orders: anders zou order_volgen.py hem meteen als "gereed" melden
    if bron == VERSPANING and sleutel not in gevolgd \
            and sleutel not in per_order(laad_gegevens("orders")[0], "ordernummer"):
        st.caption("Volgen kan niet: deze order staat niet bij de open orders uit Bemet.")
        return
    vak = f"volg_{bron}_{sleutel[0]}_{sleutel[1]}"
    st.session_state[vak] = sleutel in gevolgd
    st.checkbox("Volg deze order", key=vak, on_change=_opslaan, args=(bron, sleutel, vak))
    if "volg_fout" in st.session_state:
        st.error(st.session_state.pop("volg_fout"))
    if st.session_state[vak]:
        volg_uitleg()


# Na sluiten de pagina opnieuw, zodat het belletje in de tabel klopt
@st.dialog("Order", on_dismiss="rerun")
def assemblage_venster(order):
    st.caption(f"Productieorder {order['productienummer']}")
    st.markdown(f"### Artikel {order['artikelnummer']}")
    st.caption(" · ".join(d for d in (order.get("klant"), order.get("omschrijving")) if d))
    volg_vinkje(ASSEMBLAGE, order["productienummer"], order["artikelnummer"])
