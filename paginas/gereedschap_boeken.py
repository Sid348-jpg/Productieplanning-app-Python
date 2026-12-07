import streamlit as st

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN
from data.machines import machines_van, plaats_van_machine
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
from utils.status import _haal_tabel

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


def machine_opties(nummer):
    """
    Keuzes (bewerkingsplaats, machine) voor een order: eerst de machines waar de order
    op gestart is (de machine waar hij nu draait staat bovenaan), daarna alle andere machines.
    """
    runs = _haal_tabel("order_starts")
    opties, lopend = [], set()
    if not runs.empty and "productieordernr" in runs.columns:
        van_order = runs[runs["productieordernr"].astype(str).str.strip() == nummer]
        for _, r in van_order.sort_values("gestart_op", ascending=False).iterrows():
            optie = (str(r.get("bewerkingsplaats") or "").strip(), str(r.get("machine") or "").strip())
            if optie[1] and optie not in opties:
                opties.append(optie)
            if optie[1] and (r.get("gestopt_op") is None or str(r.get("gestopt_op")) in ("", "nan", "None", "NaT")):
                lopend.add(optie)
    opties.sort(key=lambda o: o not in lopend)  # wat nu draait eerst (sorteren houdt volgorde)
    bekend = {m for _, m in opties}
    for b in BEWERKINGSPLAATSEN:
        if not b["groep"]:
            continue
        for m in machines_van(b["plaats"]):
            if m not in bekend:
                opties.append((plaats_van_machine(m), m))
    return opties, lopend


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

    opties, lopend = machine_opties(nummer)

    def machine_tekst(optie):
        plaats, machine = optie
        tekst = machine if plaats in ("", machine) else f"{machine} ({plaats})"
        return f"▶ {tekst} - draait nu" if optie in lopend else tekst

    machine_keuze = st.selectbox(
        "Machine", opties, index=0 if opties and opties[0] in lopend else None,
        format_func=machine_tekst, placeholder="Kies de machine waarop je werkt",
        key=f"gb_machine_{nummer}",
    )

    aantal = st.number_input("Aantal", min_value=1, value=1, step=1, key="gb_aantal")

    if st.button("Boeken", type="primary", width="stretch", key="gb_boeken"):
        if not code:
            st.warning("Kies eerst het gereedschap.")
        elif not machine_keuze:
            st.warning("Kies de machine waarop je werkt.")
        elif code == NIEUW and not nieuwe_code.strip():
            st.warning("Vul de code van het nieuwe gereedschap in.")
        else:
            gekozen = code
            if code == NIEUW:
                gekozen = nieuwe_code.strip()
                if gekozen not in omschrijving:
                    voeg_artikel_toe(gekozen, nieuwe_omschrijving)
            boek(nummer, order_info[nummer].get("artikelnummer"), gekozen, int(aantal),
                 machine_keuze[0], machine_keuze[1])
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
                f"({b.get('machine') or 'machine onbekend'}, {str(b['geboekt_op'])[:10]}, "
                f"{str(b['geboekt_door']).split('@')[0]})"
            )
            if str(b["geboekt_door"]).lower() == mijn_email or st.session_state.get("is_beheerder"):
                if knop.button("🗑", key=f"gb_weg_{b['id']}", help="Deze boeking verwijderen"):
                    verwijder_boeking(b["id"])
                    st.rerun(scope="fragment")


boek_formulier()
