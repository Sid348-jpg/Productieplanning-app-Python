import streamlit as st

from utils.gereedschap_kosten_opslag import (
    boek,
    laad_artikelen,
    laad_boekingen,
    verwijder_boeking,
    voeg_artikel_toe,
)
from utils.gereedschap_opslag import huidige_email
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens

NIEUW = "+ Nieuw gereedschap..."

pagina_kop("paginas/gereedschap_boeken.py")

orders, _ = laad_gegevens("orders")
if not orders:
    st.info("Er zijn nog geen orders geïmporteerd.")
    st.stop()

try:
    artikelen = laad_artikelen()
    boekingen = laad_boekingen()
except Exception as fout:
    st.error(f"De gereedschapslijst is niet te lezen (is de SQL al uitgevoerd?): {fout}")
    st.stop()

order_info = {str(o["ordernummer"]).strip(): o for o in orders}


def order_tekst(nummer):
    o = order_info[nummer]
    return f"{nummer} - {o.get('artikelnummer', '')} - {o.get('omschrijving', '')}"


@st.fragment
def boek_formulier():
    # De order: typ een deel van het ordernummer, artikelnummer of de omschrijving
    nummer = st.selectbox(
        "Order", list(order_info), index=None, format_func=order_tekst,
        placeholder="Kies of zoek een order", key="gb_order",
    )
    if not nummer:
        return

    # Gereedschap dat al op deze order is geboekt staat bovenaan
    eerder = {b["code"] for b in boekingen if str(b["ordernummer"]) == nummer}
    omschrijving = {a["code"]: a.get("omschrijving") or "" for a in artikelen}
    codes = sorted(omschrijving, key=lambda c: (c not in eerder, c))

    def gereedschap_tekst(code):
        if code == NIEUW:
            return NIEUW
        tekst = f"{code} - {omschrijving[code]}" if omschrijving[code] else code
        return f"★ {tekst}" if code in eerder else tekst

    code = st.selectbox(
        "Gereedschap", codes + [NIEUW], index=None, format_func=gereedschap_tekst,
        placeholder="Kies of zoek gereedschap", key="gb_code",
    )
    nieuwe_code = nieuwe_omschrijving = ""
    if code == NIEUW:
        nieuwe_code = st.text_input("Code van het gereedschap", key="gb_nieuwe_code")
        nieuwe_omschrijving = st.text_input("Omschrijving", key="gb_nieuwe_omschrijving")

    aantal = st.number_input("Aantal", min_value=1, value=1, step=1, key="gb_aantal")

    if st.button("Boeken", type="primary", width="stretch", key="gb_boeken"):
        if not code:
            st.warning("Kies eerst het gereedschap.")
        elif code == NIEUW and not nieuwe_code.strip():
            st.warning("Vul de code van het nieuwe gereedschap in.")
        else:
            gekozen = code
            if code == NIEUW:
                gekozen = nieuwe_code.strip()
                if gekozen not in omschrijving:
                    voeg_artikel_toe(gekozen, nieuwe_omschrijving)
            boek(nummer, order_info[nummer].get("artikelnummer"), gekozen, int(aantal))
            st.success(f"Geboekt: {int(aantal)} × {gekozen} op order {nummer}.")
            st.rerun(scope="fragment")

    # Wat er al op deze order is geboekt (alleen aantallen, geen bedragen)
    regels = [b for b in boekingen if str(b["ordernummer"]) == nummer]
    if regels:
        st.subheader("Al geboekt op deze order")
        mijn_email = (huidige_email() or "").lower()
        for b in regels[:30]:
            tekst, knop = st.columns([5, 1], vertical_alignment="center")
            tekst.write(
                f"{int(b['aantal'])} × {b['code']} "
                f"({str(b['geboekt_op'])[:10]}, {str(b['geboekt_door']).split('@')[0]})"
            )
            if str(b["geboekt_door"]).lower() == mijn_email or st.session_state.get("is_beheerder"):
                if knop.button("🗑", key=f"gb_weg_{b['id']}", help="Deze boeking verwijderen"):
                    verwijder_boeking(b["id"])
                    st.rerun(scope="fragment")


boek_formulier()
