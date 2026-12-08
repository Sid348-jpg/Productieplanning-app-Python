import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, ColumnsAutoSizeMode, GridOptionsBuilder, GridUpdateMode, JsCode

from components.barcode_scan import barcode_scan, barcode_vergeten
from components.doosje_foto import doosje_foto
from st_keyup import st_keyup

from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    groepnaam_van,
    juiste_plaats,
    omschrijving_van,
    volgorde_van,
)
from data.machines import machines_van, plaats_van_machine
from utils.gereedschap_kosten_opslag import (
    boek,
    koppel_barcode,
    laad_artikelen,
    laad_barcodes,
    laad_boekingen,
    verwijder_boeking,
    voeg_artikel_toe,
)
from utils.barcode import zoek_gereedschap
from utils.doosje_lezen import kies_uit
from utils.gereedschap_keuzes import soorten_gereedschap
from utils.gereedschap_opslag import huidige_email
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.prio import laad_handmatige_prio, prio_per_bewerking, prio_tekst, rijen_per_machine
from utils.status import GEPLAND, GEREED, _haal_tabel, _order_netjes, _sleutel, status_per_bewerking
from utils.tabel_stijl import PIL_PRIO, PIL_STATUS, TABEL_CSS, kolom_breedte, pil_renderer

RIJ_HOOGTE = 40  # zelfde als de planning: goed aan te tikken op telefoon en tablet
# Zelfde opmaak als de planning: gereed gemeld grijs, dikke lijn tussen machines
RIJ_STIJL = JsCode(
    "function(p) { var s = {background: '#ffffff', cursor: 'pointer'}; "
    "if (p.data._gereed) { s.background = '#eeeeee'; s.color = '#888888'; } "
    "if (p.data._lijn) { s.borderBottom = '3px solid #333'; } return s; }"
)
ARTIKEL_STIJL = JsCode(
    "function(p) { if (p.data && p.data._gereed) { return {color: '#888888', "
    "textDecoration: 'line-through', fontWeight: '500'}; } "
    "return {color: '#1a4fa3', textDecoration: 'underline', fontWeight: '500'}; }"
)
STATUS_PIL = pil_renderer(PIL_STATUS)
PRIO_PIL = pil_renderer(PIL_PRIO)

NIEUW = "+ Nieuw gereedschap..."
ZELF = "Zelf invullen..."

pagina_kop("paginas/gereedschap_boeken.py")

orders, _ = laad_gegevens("orders")
if not orders:
    st.info("Er zijn nog geen orders geïmporteerd.")
    st.stop()

try:
    artikelen = laad_artikelen()
    koppelingen = laad_barcodes()
    boekingen = laad_boekingen()
except Exception as fout:
    st.error(f"De gereedschapslijst is niet te lezen (is de SQL al uitgevoerd?): {fout}")
    st.stop()

order_info = {str(o["ordernummer"]).strip(): o for o in orders}

# Gekomen via de tegel Gereedschap boeken op het Dashboard (of via "Gereedschap boeken" bij
# een lopende order): machine staat al goed in de filters. Bij elke nieuwe keer openen van de
# pagina opnieuw bepaald (het formulier zelf is een fragment en draait los hiervan).
st.session_state["gb_voorkeur"] = st.session_state.pop("gb_start", None)
if st.session_state["gb_voorkeur"]:
    voorkeur = st.session_state["gb_voorkeur"]
    plaats = juiste_plaats(voorkeur["plaats"])
    st.session_state["gb_groep"] = groepnaam_van(plaats)
    st.session_state["gb_plaats"] = plaats
    st.session_state["gb_alle_orders"] = False
    # Nog geen order aangetikt (tenzij er al een is meegegeven)
    st.session_state["gb_gekozen"] = voorkeur.get("order")
    st.session_state["gb_gekozen_plaats"] = plaats if voorkeur.get("order") else None


def machinenaam(plaats):
    return omschrijving_van(plaats) or str(plaats)


def planning_regels():
    """Eén regel per open bewerking, zoals in de planning (zonder de uren per week)."""
    try:
        planning = status_per_bewerking()
    except Exception:
        return pd.DataFrame()
    if planning.empty:
        return planning
    planning = planning.copy()
    planning["plaats"] = planning["plaats"].map(juiste_plaats)
    planning["groep"] = planning["plaats"].map(groepnaam_van)
    planning["start_volgend"] = pd.to_datetime(planning["startVolgend"], format="%d-%m-%Y",
                                               errors="coerce")
    try:
        voorraad_data, _ = laad_gegevens("voorraad")
        prio_van = prio_per_bewerking(
            rijen_per_machine(planning, voorraad_data, laad_handmatige_prio()))
    except Exception:
        prio_van = {}
    tabel = (planning.sort_values("start_volgend")
             .drop_duplicates(["productienummer", "plaats"])
             .copy())
    tabel["prio"] = [prio_tekst(prio_van.get(_sleutel(nr, p)))
                     for nr, p in zip(tabel["productienummer"], tabel["plaats"])]
    tabel["_volgorde"] = tabel["plaats"].map(volgorde_van)
    return tabel.sort_values(["groep", "_volgorde", "start_volgend"])


def order_tabel(tabel):
    """
    De bewerkingen als tabel, zoals de planning bij Order starten: tik op de regel (het
    artikelnummer). Geeft (ordernummer, bewerkingsplaats) van de aangetikte regel.
    """
    tabel = tabel.reset_index(drop=True)
    gereed = tabel["app_status"] == GEREED
    grid = pd.DataFrame({
        "artikel": tabel["artikel"].astype(str),
        # Gepland staat niet in de tabel (zoals in de planning)
        "status": tabel["app_status"].where(tabel["app_status"] != GEPLAND, ""),
        "prio": tabel["prio"].where(~gereed, ""),
        "productienr": tabel["productienummer"].map(_order_netjes).astype(str),
        "omschrijving": tabel["omschrijving"].astype(str),
        "machine": tabel["plaats"].map(machinenaam),
        "plaats": tabel["plaats"],
        "start": tabel["start_volgend"].dt.strftime("%d-%m-%Y").fillna(""),
        "_gereed": gereed,
        "_lijn": tabel["plaats"] != tabel["plaats"].shift(-1),
    })
    opties = GridOptionsBuilder.from_dataframe(grid)
    # Kolommen staan vast: niet te verslepen of breder/smaller te maken
    opties.configure_default_column(sortable=False, resizable=False, filter=False,
                                    suppressMovable=True, suppressSizeToFit=True)
    opties.configure_selection("single", use_checkbox=False)
    kolommen = [  # (kolom, kopje, pil)
        ("artikel", "Artikelnummer", False), ("status", "Status", True), ("prio", "Prio", True),
        ("productienr", "Productienr", False), ("omschrijving", "Omschrijving", False),
        ("machine", "Machine", False), ("start", "Start volgend", False),
    ]
    extra = {
        "artikel": {"pinned": "left", "cellStyle": ARTIKEL_STIJL},
        "status": {"cellRenderer": STATUS_PIL},
        "prio": {"cellRenderer": PRIO_PIL},
    }
    for kolom, kop, pil in kolommen:
        b_px = kolom_breedte(grid[kolom], kop, pil)
        opties.configure_column(kolom, header_name=kop, width=b_px, minWidth=b_px,
                                **extra.get(kolom, {}))
    for verborgen in ("plaats", "_gereed", "_lijn"):
        opties.configure_column(verborgen, hide=True)
    opties.configure_grid_options(getRowStyle=RIJ_STIJL, suppressCellFocus=True,
                                  rowHeight=RIJ_HOOGTE, alwaysShowHorizontalScroll=True)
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
        selectie = [] if selectie.empty else [selectie.iloc[0].to_dict()]
    if isinstance(selectie, list) and selectie:
        return str(selectie[0]["productienr"]), selectie[0]["plaats"]
    return None


def kies_order():
    """
    Filters (machinegroep, machine, zoeken) en de tabel met bewerkingen. Geeft het gekozen
    ordernummer, of None. "Order staat niet in de lijst" geeft het zoekvak met alle orders.
    """
    gekozen = st.session_state.get("gb_gekozen")
    if gekozen in order_info:
        o = order_info[gekozen]
        st.subheader(f"{o.get('artikelnummer', '')} · order {gekozen}")
        if o.get("omschrijving"):
            st.caption(o["omschrijving"])
        if st.button("← Andere order", key="gb_andere"):
            st.session_state["gb_gekozen"] = None
            st.session_state["gb_teller"] = st.session_state.get("gb_teller", 0) + 1
            st.rerun(scope="fragment")
        return gekozen

    if st.toggle("Order staat niet in de lijst", key="gb_alle_orders"):
        return st.selectbox(
            "Order", list(order_info), index=None, format_func=order_tekst,
            placeholder="Kies of zoek een order", key="gb_order",
        )

    tabel = planning_regels()
    groep_kolom, plaats_kolom, zoek_kolom = st.columns([1, 1, 2])
    with groep_kolom:
        groep = st.selectbox(
            "Machinegroep",
            ["Alle machinegroepen"] + [f"{l} - {n}" for l, n in GROEP_NAMEN.items()] + ["Zonder groep"],
            key="gb_groep",
        )
    if not tabel.empty and groep != "Alle machinegroepen":
        tabel = tabel[tabel["groep"] == groep]
    with plaats_kolom:
        plaatsen = set() if tabel.empty else set(tabel["plaats"])
        vorige = st.session_state.get("gb_plaats")
        if vorige not in (None, "Alle machines"):
            if groep in ("Alle machinegroepen", groepnaam_van(vorige)):
                plaatsen.add(vorige)  # gekozen machine blijft, ook zonder orders
            else:
                st.session_state["gb_plaats"] = "Alle machines"
        plaats = st.selectbox(
            "Machine", ["Alle machines"] + sorted(plaatsen, key=volgorde_van),
            format_func=lambda p: p if p == "Alle machines" else machinenaam(p),
            key="gb_plaats",
        )
    if not tabel.empty and plaats != "Alle machines":
        tabel = tabel[tabel["plaats"] == plaats]
    with zoek_kolom:
        zoekterm = st_keyup("Zoeken", placeholder="Zoek op artikelnummer, productienummer of "
                            "omschrijving", debounce=300, key="gb_zoek")
    if not tabel.empty and zoekterm:
        zoek = zoekterm.lower()
        tabel = tabel[
            tabel["artikel"].astype(str).str.lower().str.contains(zoek, regex=False)
            | tabel["productienummer"].astype(str).str.lower().str.contains(zoek, regex=False)
            | tabel["omschrijving"].astype(str).str.lower().str.contains(zoek, regex=False)
        ]
    if tabel.empty:
        st.info("Geen orders gevonden met deze filters. Staat de order er niet tussen? "
                "Zet 'Order staat niet in de lijst' aan.")
        return None
    st.caption("Tik op het artikelnummer van de order om gereedschap te boeken.")
    aangetikt = order_tabel(tabel)
    if aangetikt:
        st.session_state["gb_gekozen"], st.session_state["gb_gekozen_plaats"] = aangetikt
        st.rerun(scope="fragment")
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
    # De machine van de aangetikte regel staat bovenaan: de machine van het Dashboard als die
    # daar hoort, anders de machine(s) van die bewerkingsplaats. Eén machine: al gekozen.
    voorkeur = st.session_state.get("gb_voorkeur")
    plaats = st.session_state.get("gb_gekozen_plaats")
    vooraan = []
    if voorkeur and juiste_plaats(voorkeur["plaats"]) in (plaats, None):
        vooraan = [(voorkeur["plaats"], voorkeur["machine"])]
    elif plaats:
        vooraan = [(plaats, m) for m in machines_van(plaats)]
    gekozen = vooraan[0] if len(vooraan) == 1 else None
    namen = {m for _, m in vooraan}
    opties = [o for o in opties if o in lopend] + [o for o in vooraan if o not in lopend] + [
        o for o in opties if o not in lopend and o[1] not in namen]
    if gekozen and not lopend:
        opties.remove(gekozen)
        opties.insert(0, gekozen)
    bekend = {m for _, m in opties}
    for b in BEWERKINGSPLAATSEN:
        if not b["groep"]:
            continue
        for m in machines_van(b["plaats"]):
            if m not in bekend:
                opties.append((plaats_van_machine(m), m))
    return opties, lopend, gekozen


def order_tekst(nummer):
    o = order_info[nummer]
    return f"{nummer} - {o.get('artikelnummer', '')} - {o.get('omschrijving', '')}"


@st.fragment
def boek_formulier():
    nummer = kies_order()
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

    # Barcode van het doosje: kiest het gereedschap dat erbij hoort. Is het getal nog onbekend,
    # dan kies je het gereedschap hieronder zelf en wordt de barcode bij "Boeken" gekoppeld.
    barcode = barcode_scan("gb_barcode")
    if barcode:
        gevonden = zoek_gereedschap(barcode, koppelingen, omschrijving)
        if gevonden:
            st.session_state["gb_code"] = gevonden
            st.session_state.pop("gb_koppel", None)
        else:
            st.session_state["gb_koppel"] = barcode
    koppel = st.session_state.get("gb_koppel")
    if koppel:
        st.info(f"Barcode {koppel} is nog niet gekoppeld. Kies hieronder het gereedschap "
                f"(of '{NIEUW}'): bij 'Boeken' wordt de barcode eraan gekoppeld.",
                icon=":material/link:")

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

    opties, lopend, voor_gekozen = machine_opties(nummer)

    def machine_tekst(optie):
        plaats, machine = optie
        tekst = machine if plaats in ("", machine) else f"{machine} ({plaats})"
        return f"▶ {tekst} - draait nu" if optie in lopend else tekst

    machine_keuze = st.selectbox(
        "Machine", opties, index=0 if opties and (opties[0] in lopend or opties[0] == voor_gekozen) else None,
        format_func=machine_tekst, placeholder="Kies de machine waarop je werkt",
        key=f"gb_machine_{nummer}",
    )

    # Wisselplaat: aantal platen in totaal + hoeveel snijkanten er gebruikt zijn
    info = next((a for a in artikelen if a["code"] == code), {})
    is_plaat = nieuw_is_plaat if code == NIEUW else bool(info.get("is_wisselplaat"))
    kanten_per_plaat = nieuw_kanten if code == NIEUW else info.get("snijkanten_per_plaat")
    aantal = st.number_input("Platen in totaal" if is_plaat else "Aantal",
                             min_value=1, value=1, step=1, key="gb_aantal")
    nageslepen = st.segmented_control(
        "Nieuw of nageslepen", ["Nieuw", "Nageslepen"], default="Nieuw",
        key="gb_soort", width="stretch",
    ) == "Nageslepen"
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
                 machine_keuze[0], machine_keuze[1], snijkanten, nageslepen)
            if koppel:
                koppel_barcode(koppel, gekozen)
                st.session_state.pop("gb_koppel", None)
            barcode_vergeten("gb_barcode")
            st.success(f"Geboekt: {int(aantal)} × {gekozen}" + (" (nageslepen)" if nageslepen else "")
                       + f" op order {nummer}.")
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
                + (" (nageslepen)" if b.get("nageslepen") else "")
                + (f", {int(b['snijkanten_gebruikt'])} snijkanten" if b.get("snijkanten_gebruikt") else "")
                + f" ({b.get('machine') or 'machine onbekend'}, {str(b['geboekt_op'])[:10]}, "
                f"{str(b['geboekt_door']).split('@')[0]})"
            )
            if str(b["geboekt_door"]).lower() == mijn_email or st.session_state.get("is_beheerder"):
                if knop.button("🗑", key=f"gb_weg_{b['id']}", help="Deze boeking verwijderen"):
                    verwijder_boeking(b["id"])
                    st.rerun(scope="fragment")


boek_formulier()
