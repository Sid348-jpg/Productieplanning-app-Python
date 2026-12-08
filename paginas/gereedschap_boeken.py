import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, ColumnsAutoSizeMode, GridOptionsBuilder, GridUpdateMode, JsCode

from components.doosje_foto import doosje_foto
from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, juiste_plaats
from data.machines import machines_van, plaats_van_machine
from utils.gereedschap_kosten_opslag import (
    boek,
    laad_artikelen,
    laad_boekingen,
    verwijder_boeking,
    voeg_artikel_toe,
)
from utils.doosje_lezen import kies_uit
from utils.gereedschap_keuzes import soorten_gereedschap
from utils.gereedschap_opslag import huidige_email
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.status import GEREED, _haal_tabel, status_per_bewerking
from utils.tabel_stijl import TABEL_CSS

RIJ_HOOGTE = 40  # zelfde als de planning: goed aan te tikken op telefoon en tablet
RIJ_STIJL = JsCode("function(p) { return {background: '#ffffff', cursor: 'pointer'}; }")
ARTIKEL_STIJL = JsCode(
    "function(p) { return {color: '#1a4fa3', textDecoration: 'underline', fontWeight: '500'}; }"
)

NIEUW = "+ Nieuw gereedschap..."
ZELF = "Zelf invullen..."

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

# Gekomen via de tegel Gereedschap boeken op het Dashboard: machine staat al goed en we tonen
# alleen de orders van die machine. Bij elke nieuwe keer openen van de pagina opnieuw bepaald
# (het formulier zelf is een fragment en draait los hiervan).
st.session_state["gb_voorkeur"] = st.session_state.pop("gb_start", None)
if st.session_state["gb_voorkeur"]:
    # Nieuwe machine gekozen: nog geen order aangetikt (tenzij er al een is meegegeven)
    st.session_state["gb_gekozen"] = st.session_state["gb_voorkeur"].get("order")


def orders_van_machine(plaats, machine):
    """
    Open orders die op deze machine gepland staan of er nu draaien: (ordernummers, de
    ordernummers die er nu draaien).
    """
    gevonden, lopend = set(), set()
    try:
        planning = status_per_bewerking()
        if not planning.empty:
            open_regels = planning[planning["app_status"] != GEREED]
            for order, p in zip(open_regels["productienummer"], open_regels["plaats"]):
                if juiste_plaats(p) == plaats:
                    gevonden.add(str(order).strip())
    except Exception:
        pass
    runs = _haal_tabel("order_starts")
    if not runs.empty and {"productieordernr", "machine", "gestopt_op"} <= set(runs.columns):
        nu = runs[(runs["machine"] == machine) & runs["gestopt_op"].isna()]
        lopend = {str(o).strip() for o in nu["productieordernr"]}
        gevonden |= lopend
    return [o for o in order_info if o in gevonden], lopend


def order_tabel(nummers, lopend):
    """
    Tabel met de orders van de machine, zoals de planning bij Order starten: tik op de
    regel (het artikelnummer) om gereedschap te boeken. Geeft het aangetikte ordernummer.
    """
    nummers = sorted(nummers, key=lambda n: n not in lopend)  # wat nu draait bovenaan
    grid = pd.DataFrame({
        "artikel": [str(order_info[n].get("artikelnummer") or "") for n in nummers],
        "productienr": nummers,
        "omschrijving": [str(order_info[n].get("omschrijving") or "") for n in nummers],
        "status": ["Draait nu" if n in lopend else "" for n in nummers],
    })
    opties = GridOptionsBuilder.from_dataframe(grid)
    opties.configure_default_column(sortable=False, resizable=True, filter=False,
                                    suppressSizeToFit=True)
    opties.configure_selection("single", use_checkbox=False)
    opties.configure_column("artikel", header_name="Artikelnummer", width=160, minWidth=160,
                            pinned="left", cellStyle=ARTIKEL_STIJL)
    opties.configure_column("productienr", header_name="Productienr", width=110, minWidth=110)
    opties.configure_column("omschrijving", header_name="Omschrijving", flex=1, minWidth=200,
                            suppressSizeToFit=False)
    opties.configure_column("status", header_name="Status", width=100, minWidth=100)
    opties.configure_grid_options(getRowStyle=RIJ_STIJL, suppressCellFocus=True,
                                  rowHeight=RIJ_HOOGTE)
    antwoord = AgGrid(
        grid,
        gridOptions=opties.build(),
        height=min(56 + RIJ_HOOGTE * len(grid), 600),
        update_mode=GridUpdateMode.SELECTION_CHANGED,
        columns_auto_size_mode=ColumnsAutoSizeMode.NO_AUTOSIZE,
        fit_columns_on_grid_load=False,
        allow_unsafe_jscode=True,
        theme="streamlit",
        custom_css=TABEL_CSS,
        key=f"gb_grid_{st.session_state.get('gb_teller', 0)}",
    )
    selectie = antwoord.selected_rows
    if isinstance(selectie, pd.DataFrame):
        return None if selectie.empty else str(selectie.iloc[0]["productienr"])
    if isinstance(selectie, list) and selectie:
        return str(selectie[0]["productienr"])
    return None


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
    voorkeur = st.session_state.get("gb_voorkeur")
    if voorkeur:  # de machine van het Dashboard staat bovenaan
        gekozen = (voorkeur["plaats"], voorkeur["machine"])
        opties = [gekozen] + [o for o in opties if o[1] != gekozen[1]]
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
    # De order. Via het Dashboard (machine gekozen): een tabel met de orders van die machine,
    # tik op de regel. Anders (of met "Alle orders tonen"): zoeken in alle orders.
    voorkeur = st.session_state.get("gb_voorkeur")
    beschikbaar = list(order_info)
    nummer = None
    if voorkeur:
        van_machine, lopend = orders_van_machine(voorkeur["plaats"], voorkeur["machine"])
        alle = st.session_state.get("gb_alle_orders")
        gekozen = st.session_state.get("gb_gekozen")
        if gekozen in order_info and not alle:
            # Order aangetikt: welke het is, en terug naar de lijst
            o = order_info[gekozen]
            st.subheader(f"{o.get('artikelnummer', '')} · order {gekozen}")
            if o.get("omschrijving"):
                st.caption(o["omschrijving"])
            if st.button("← Andere order", key="gb_andere"):
                st.session_state["gb_gekozen"] = None
                st.session_state["gb_teller"] = st.session_state.get("gb_teller", 0) + 1
                st.rerun(scope="fragment")
            nummer = gekozen
        else:
            if van_machine and not alle:
                st.info(f"Orders van {voorkeur['machine']}: tik op het artikelnummer.",
                        icon=":material/touch_app:")
                aangetikt = order_tabel(van_machine, lopend)
                if aangetikt:
                    st.session_state["gb_gekozen"] = aangetikt
                    st.rerun(scope="fragment")
            elif not van_machine:
                st.warning(f"Geen open orders gevonden voor {voorkeur['machine']}; "
                           "zoek de order in alle orders.")
            if van_machine:
                st.toggle("Alle orders tonen", key="gb_alle_orders")
            if not van_machine or alle:
                nummer = st.selectbox(
                    "Order", beschikbaar, index=None, format_func=order_tekst,
                    placeholder="Kies of zoek een order", key="gb_order",
                )
            if not nummer:
                return
    else:
        nummer = st.selectbox(
            "Order", beschikbaar, index=None, format_func=order_tekst,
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

    # Foto van het doosje: kiest het gereedschap, of vult een nieuw gereedschap in
    soorten = soorten_gereedschap([a.get("soort") for a in artikelen])
    gelezen = doosje_foto("gb_doosje", soorten)
    if gelezen:
        gevonden = kies_uit(omschrijving, gelezen["code"])
        if gevonden:
            st.session_state["gb_code"] = gevonden
        else:
            st.session_state["gb_code"] = NIEUW
            st.session_state["gb_nieuwe_code"] = gelezen["code"]
            st.session_state["gb_nieuwe_omschrijving"] = ", ".join(
                t for t in (gelezen["omschrijving"], gelezen["afmeting"], gelezen["kwaliteit"]) if t)
            st.session_state["gb_nieuw_plaat"] = gelezen["is_wisselplaat"]
            if gelezen["snijkanten_per_plaat"]:
                st.session_state["gb_nieuw_kanten"] = gelezen["snijkanten_per_plaat"]
            soort = kies_uit(soorten, gelezen["soort"]) or (
                "Wisselplaat" if gelezen["is_wisselplaat"] else None)
            if soort:
                st.session_state["gb_nieuw_soort"] = soort
            elif gelezen["soort"]:
                st.session_state["gb_nieuw_soort"] = ZELF
                st.session_state["gb_nieuw_soort_zelf"] = gelezen["soort"]

    code = st.selectbox(
        "Gereedschap", codes + [NIEUW], index=None, format_func=gereedschap_tekst,
        placeholder="Kies of zoek gereedschap", key="gb_code",
    )
    nieuwe_code = nieuwe_omschrijving = ""
    nieuw_is_plaat, nieuw_kanten, nieuw_soort = False, None, ""
    if code == NIEUW:
        nieuwe_code = st.text_input("Code van het gereedschap", key="gb_nieuwe_code")
        nieuwe_omschrijving = st.text_input("Omschrijving", key="gb_nieuwe_omschrijving")
        soort_keuze = st.selectbox("Soort gereedschap", soorten + [ZELF], index=None,
                                   placeholder="Kies...", key="gb_nieuw_soort")
        nieuw_soort = (st.text_input("Eigen soort", key="gb_nieuw_soort_zelf").strip()
                       if soort_keuze == ZELF else soort_keuze or "")
        nieuw_is_plaat = st.checkbox("Dit is een wisselplaat", key="gb_nieuw_plaat")
        if nieuw_is_plaat:
            nieuw_kanten = st.number_input("Snijkanten per plaat", min_value=1, value=2, step=1,
                                           key="gb_nieuw_kanten")

    opties, lopend = machine_opties(nummer)

    def machine_tekst(optie):
        plaats, machine = optie
        tekst = machine if plaats in ("", machine) else f"{machine} ({plaats})"
        return f"▶ {tekst} - draait nu" if optie in lopend else tekst

    machine_keuze = st.selectbox(
        "Machine", opties, index=0 if opties and (opties[0] in lopend or voorkeur) else None,
        format_func=machine_tekst, placeholder="Kies de machine waarop je werkt",
        key=f"gb_machine_{nummer}",
    )

    # Wisselplaat: aantal platen in totaal + hoeveel snijkanten er gebruikt zijn
    info = next((a for a in artikelen if a["code"] == code), {})
    is_plaat = nieuw_is_plaat if code == NIEUW else bool(info.get("is_wisselplaat"))
    kanten_per_plaat = nieuw_kanten if code == NIEUW else info.get("snijkanten_per_plaat")
    aantal = st.number_input("Platen in totaal" if is_plaat else "Aantal",
                             min_value=1, value=1, step=1, key="gb_aantal")
    snijkanten = None
    if is_plaat:
        snijkanten = st.number_input(
            "Snijkanten gebruikt (in totaal)", min_value=0, value=0, step=1, key="gb_snijkanten",
            help=f"Een plaat heeft {kanten_per_plaat} snijkanten." if kanten_per_plaat else None,
        )

    if st.button("Boeken", type="primary", width="stretch", key="gb_boeken"):
        if not code:
            st.warning("Kies eerst het gereedschap.")
        elif not machine_keuze:
            st.warning("Kies de machine waarop je werkt.")
        elif code == NIEUW and not nieuwe_code.strip():
            st.warning("Vul de code van het nieuwe gereedschap in.")
        elif is_plaat and not snijkanten:
            st.warning("Vul in hoeveel snijkanten je hebt gebruikt.")
        elif is_plaat and kanten_per_plaat and snijkanten > aantal * kanten_per_plaat:
            st.warning(
                f"{int(aantal)} platen hebben samen maar {int(aantal * kanten_per_plaat)} snijkanten. "
                "Controleer het aantal platen en snijkanten."
            )
        else:
            gekozen = code
            if code == NIEUW:
                gekozen = nieuwe_code.strip()
                if gekozen not in omschrijving:
                    voeg_artikel_toe(gekozen, nieuwe_omschrijving, nieuw_is_plaat, nieuw_kanten, nieuw_soort)
            boek(nummer, order_info[nummer].get("artikelnummer"), gekozen, int(aantal),
                 machine_keuze[0], machine_keuze[1], snijkanten)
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
                f"{int(b['aantal'])} × {b['code']}"
                + (f", {int(b['snijkanten_gebruikt'])} snijkanten" if b.get("snijkanten_gebruikt") else "")
                + f" ({b.get('machine') or 'machine onbekend'}, {str(b['geboekt_op'])[:10]}, "
                f"{str(b['geboekt_door']).split('@')[0]})"
            )
            if str(b["geboekt_door"]).lower() == mijn_email or st.session_state.get("is_beheerder"):
                if knop.button("🗑", key=f"gb_weg_{b['id']}", help="Deze boeking verwijderen"):
                    verwijder_boeking(b["id"])
                    st.rerun(scope="fragment")


boek_formulier()
