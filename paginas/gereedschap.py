import datetime as dt

import altair as alt
import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, ColumnsAutoSizeMode, GridOptionsBuilder, GridUpdateMode, JsCode

from components.barcode_scan import barcode_scan, barcode_vergeten
from components.gereedschap_details import test_details
from utils import gereedschap_berekening as bk
from utils import gereedschap_catalogus as cat
from utils import gereedschap_export as ex
from utils import gereedschap_grafiek as gr
from utils import gereedschap_instelblad as ib
from utils import gereedschap_keuzes as kz
from utils import gereedschap_opslag as op
from utils import gereedschap_overzicht as ov
from utils.barcode import zoek_test
from utils.opslag import laad_gegevens
from utils.tabel_stijl import TABEL_CSS
from utils.menu import pagina_kop

pagina_kop("paginas/gereedschap.py")

BEWERKINGEN = ["Draaien", "Frezen", "Vertanden"]
STANDAARD_TYPES = kz.STANDAARD_TYPES
NIEUW = "+ Nieuw..."
ZELF = "Zelf invullen..."

# Snijgegevens per soort bewerking staan in utils/gereedschap_keuzes.py
DECIMALEN = {"%d": 0, "%.0f": 0, "%.1f": 1, "%.2f": 2, "%.3f": 3}

RIJ_HOOGTE = 40  # hoog genoeg om op telefoon en tablet aan te tikken

# Teller: na opslaan krijgt het formulier nieuwe sleutels, zodat alles leeg wordt
if "gt_nr" not in st.session_state:
    st.session_state.gt_nr = 0
# Teller voor de tabel: na een klik krijgt de tabel een nieuwe sleutel,
# zodat het venster niet steeds opnieuw opent
if "gt_tabel_nr" not in st.session_state:
    st.session_state.gt_tabel_nr = 0


def k(naam):
    return f"gt_{naam}_{st.session_state.gt_nr}"


def keuze_met_nieuw(label, opties, sleutel, nieuw_label):
    """Keuzelijst met onderaan '+ Nieuw...'; dan verschijnt een tekstvak."""
    keuze = st.selectbox(
        label, opties + [NIEUW], index=None,
        placeholder="Kies...", key=k(sleutel),
    )
    if keuze == NIEUW:
        return st.text_input(nieuw_label, key=k(sleutel + "_nieuw")).strip()
    return keuze or ""


def vul_uit_test(gegevens, namen_lev, types):
    """Gegevens van een eerdere test (bij een gescande barcode) in de (nog niet getekende)
    velden van het formulier zetten."""
    if gegevens.get("code"):
        st.session_state[k("gereedschap")] = gegevens["code"]
    lev = kz.kies_uit(namen_lev, gegevens.get("leverancier"))
    if lev:
        st.session_state[k("leverancier")] = lev
    elif gegevens.get("leverancier"):
        st.session_state[k("leverancier")] = NIEUW
        st.session_state[k("leverancier_nieuw")] = gegevens["leverancier"]
    soort = kz.kies_uit(types, gegevens.get("soort"))
    if soort:
        st.session_state[k("type")] = soort
    elif gegevens.get("soort"):
        st.session_state[k("type")] = ZELF
        st.session_state[k("type_nieuw")] = gegevens["soort"]
    if gegevens.get("houder"):
        st.session_state[k("houder")] = gegevens["houder"]


def vul_uit_catalogus(regel, namen_lev):
    """Code, omschrijving, leverancier en prijs uit de catalogus in de (nog niet getekende) velden."""
    st.session_state[k("gereedschap")] = regel["code"]
    st.session_state[k("omschrijving")] = regel.get("omschrijving") or ""
    lev = kz.kies_uit(namen_lev, regel.get("leverancier"))
    if lev:
        st.session_state[k("leverancier")] = lev
    else:
        st.session_state[k("leverancier")] = NIEUW
        st.session_state[k("leverancier_nieuw")] = regel["leverancier"]
    if regel.get("prijs") is not None:
        st.session_state[k("prijs")] = float(regel["prijs"])


def getalveld(label, sleutel, stap, opmaak):
    if opmaak == "%d":
        return st.number_input(label, value=None, min_value=0, step=1, key=k(sleutel))
    return st.number_input(
        label, value=None, min_value=0.0, step=stap, format=opmaak, key=k(sleutel)
    )


def snedes_invoer():
    """Snedes invullen: per snede lengte en ap. Een nieuwe snede krijgt de
    waarden van de vorige, die je kunt aanpassen. Geeft de volledige snedes terug."""
    aantal_key = k("snedes_aantal")
    aantal = st.session_state.setdefault(aantal_key, 1)
    snedes = []
    for i in range(aantal):
        kol1, kol2 = st.columns(2)
        lengte = kol1.number_input(f"Snede {i + 1}: lengte (mm)", value=None, min_value=0.0,
                                   step=1.0, format="%.1f", key=k(f"snede_L_{i}"))
        ap = kol2.number_input(f"Snede {i + 1}: ap (mm)", value=None, min_value=0.0,
                               step=0.1, format="%.2f", key=k(f"snede_ap_{i}"))
        if lengte and ap:
            snedes.append({"lengte": lengte, "ap": ap})
    kol1, kol2 = st.columns(2)
    if kol1.button("+ Snede toevoegen", key=k("snede_plus"), width="stretch"):
        st.session_state[k(f"snede_L_{aantal}")] = st.session_state.get(k(f"snede_L_{aantal - 1}"))
        st.session_state[k(f"snede_ap_{aantal}")] = st.session_state.get(k(f"snede_ap_{aantal - 1}"))
        st.session_state[aantal_key] = aantal + 1
        st.rerun()
    if kol2.button("Laatste snede weg", key=k("snede_min"), width="stretch",
                   disabled=aantal <= 1):
        for veld in ("L", "ap"):
            st.session_state.pop(k(f"snede_{veld}_{aantal - 1}"), None)
        st.session_state[aantal_key] = aantal - 1
        st.rerun()
    return snedes


def snedes_samenvatting(test):
    """Totale afgelegde weg en een tabel per snede."""
    regels = bk.snedes_overzicht(test)
    if not regels:
        st.caption("Vul per snede de lengte en ap in.")
        return
    totaal = sum(r["lengte"] for r in regels)
    ap_totaal = sum(r["ap"] for r in regels)
    tekst = (f"**Afgelegde weg: {toon_getal(totaal, 'mm', 1)}** in {len(regels)} snede(s) · "
             f"totale ap {toon_getal(ap_totaal, 'mm', 2)}")
    d = bk.getal(test.get("diameter"))
    if bk.rekenwijze(test) == "draaien" and d:
        tekst += f" · diameter {toon_getal(d, '', 1)} → {toon_getal(d - 2 * ap_totaal, 'mm', 1)}"
    st.markdown(tekst)
    tabel = pd.DataFrame([{
        "Snede": i + 1, "Lengte (mm)": r["lengte"], "ap (mm)": r["ap"],
        "D (mm)": r["diameter"], "n (omw/min)": None if r["n"] is None else round(r["n"]),
        "Tijd (sec)": None if r["tijd"] is None else round(r["tijd"], 1),
    } for i, r in enumerate(regels)])
    if bk.rekenwijze(test) != "draaien":
        tabel = tabel.drop(columns=["D (mm)", "n (omw/min)"])
    st.dataframe(tabel, hide_index=True, width="stretch")


def spiebaan_samenvatting(info):
    """Slagen per minuut, aantal slagen en snedediepte per slag."""
    st.markdown(
        f"Slaglengte **{info['slaglengte']} mm** · slagen per minuut "
        f"**{toon_getal(info['slagen_per_min'], '', 0)}** · aantal slagen "
        f"**{toon_getal(info['aantal_slagen'], '', 0)}** · snedediepte per slag "
        f"**{toon_getal(info['diepte_per_slag'], 'mm', 3)}**")


def toon_getal(waarde, eenheid, decimalen):
    if waarde is None:
        return "-"
    tekst = f"{waarde:,.{decimalen}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{tekst} {eenheid}".strip()


def benchmark_tekst(test):
    return "Geen benchmark" if test is None else op.benchmark_label(test)


def verschil_euro(bedrag):
    if bedrag is None:
        return None
    teken = "+" if bedrag >= 0 else "-"
    return f"{teken}{toon_getal(abs(bedrag), '', 2)} € t.o.v. benchmark"


def verschil(waarde, bm_waarde):
    pct = bk.verschil_procent(waarde, bm_waarde)
    if pct is None:
        return None
    return f"{pct:+.0f}% t.o.v. benchmark"


tests = op.laad_tests()

melding = st.session_state.pop("gt_melding", None)
if melding:
    st.success("Test opgeslagen." if melding is True else melding)

tab_nieuw, tab_overzicht, tab_grafiek, tab_instelblad = st.tabs(
    ["Nieuwe test", "Overzicht", "Grafiek", "Instelblad"])

# =====================================================================
# Tabblad: Nieuwe test
# =====================================================================
with tab_nieuw:
    # Een bekende barcode vult leverancier, type, code en houder alvast in
    # (vóór de velden zelf, zodat de waarden er al in staan als ze getekend worden)
    namen_lev = [l["naam"] for l in op.laad_leveranciers()]
    eigen_types = [t for t in op.unieke_waarden(tests, "gereedschap_type")
                   if t not in STANDAARD_TYPES]
    catalogus = op.laad_catalogus()
    zoek_tekst = st.text_input(
        "Code of barcode zoeken in de catalogus", key=k("cat_zoek"),
        placeholder="Tik de code in of scan de barcode",
        help="Vult omschrijving, leverancier en prijs in uit de prijslijst (Beheer, Catalogus).",
    ).strip()
    gevonden_cat = None
    if zoek_tekst and zoek_tekst != st.session_state.get(k("cat_zoek_laatste")):
        st.session_state[k("cat_zoek_laatste")] = zoek_tekst
        gevonden_cat = cat.zoek(catalogus, zoek_tekst)
        if gevonden_cat:
            vul_uit_catalogus(gevonden_cat, namen_lev)
            st.session_state[k("cat_bar")] = gevonden_cat.get("ean") or ""
            st.success(f"{gevonden_cat['leverancier']} {gevonden_cat['code']}: omschrijving, "
                       "leverancier en prijs ingevuld. Controleer ze.")
        else:
            st.warning("Niet in de catalogus. Vul de gegevens zelf in.")
    barcode = barcode_scan("gt_barcode")
    if barcode:
        uit_cat = cat.zoek(catalogus, barcode)
        eerder = None if uit_cat else zoek_test(barcode, tests)
        if uit_cat:
            vul_uit_catalogus(uit_cat, namen_lev)
            st.success(f"Barcode {barcode}: {uit_cat['leverancier']} {uit_cat['code']} uit de "
                       "catalogus ingevuld. Controleer de gegevens.")
        elif eerder:
            vul_uit_test({"code": eerder.get("gereedschap"), "leverancier": eerder.get("leverancier"),
                            "soort": eerder.get("gereedschap_type"), "houder": eerder.get("houder")},
                           namen_lev, STANDAARD_TYPES + eigen_types)
            st.success(f"Barcode {barcode}: gegevens van een eerdere test ingevuld. Controleer ze.")
        else:
            st.info(f"Barcode {barcode} is nieuw. Vul de gegevens in; bij 'Test opslaan' wordt "
                    "de barcode aan deze test gekoppeld.")

    st.subheader("Algemeen")
    kol1, kol2 = st.columns(2)
    with kol1:
        bewerking = st.selectbox("Bewerking", BEWERKINGEN, key=k("bewerking"))
    with kol2:
        soort = st.selectbox(
            "Soort bewerking", bk.SOORTEN[bewerking], index=None,
            placeholder="Kies...", key=k(f"soort_{bewerking}"),
        )
    datum = st.date_input("Datum", value=dt.date.today(), format="DD-MM-YYYY", key=k("datum"))

    # Artikelnummer: zoeken in de F-artikelen uit de voorraad
    voorraad, _ = laad_gegevens("voorraad")
    artikelen = kz.f_artikelen(voorraad)
    if artikelen:
        artikelnummer = st.selectbox(
            "Artikelnummer (F-artikel)", list(artikelen), index=None,
            format_func=lambda nr: f"{nr} - {artikelen[nr]}" if artikelen[nr] else nr,
            placeholder="Typ om te zoeken...", key=k("artikel"),
        ) or ""
    else:
        st.caption("Geen voorraad geïmporteerd: artikelnummer zelf invullen.")
        artikelnummer = st.text_input("Artikelnummer", key=k("artikel")).strip()

    # Machine: keuzelijst met de machines van deze bewerking
    machines = kz.machines_voor(bewerking)
    plaats_van = dict(machines)
    bewerkingsplaats = st.selectbox(
        "Machine", list(plaats_van), index=None,
        format_func=lambda m: f"{m} ({plaats_van[m]})",
        placeholder="Kies...", key=k("plaats"),
    ) or ""

    kol1, kol2 = st.columns(2)
    with kol1:
        materiaal = keuze_met_nieuw(
            "Materiaal", op.unieke_waarden(tests, "materiaal"), "materiaal",
            "Nieuw materiaal (bijv. 42CrMo4)",
        )
    with kol2:
        seriegrootte = st.number_input(
            "Seriegrootte (stuks)", value=None, min_value=1, step=1, key=k("serie"),
        )

    # Leverancier met logo erachter
    kol_lev, kol_logo = st.columns([3, 1], vertical_alignment="bottom")
    with kol_lev:
        leverancier = keuze_met_nieuw(
            "Leverancier", namen_lev, "leverancier", "Naam nieuwe leverancier"
        )
    with kol_logo:
        link = op.logo_link(leverancier) if leverancier in namen_lev else None
        if link:
            st.image(link, width=110)

    # Type gereedschap
    type_keuze = st.selectbox(
        "Type gereedschap", STANDAARD_TYPES + eigen_types + [ZELF],
        index=None, placeholder="Kies...", key=k("type"),
    )
    if type_keuze == ZELF:
        gereedschap_type = st.text_input("Eigen type", key=k("type_nieuw")).strip()
    else:
        gereedschap_type = type_keuze or ""

    kol1, kol2 = st.columns(2)
    with kol1:
        gereedschap = st.text_input(
            "Gereedschap / code", placeholder="CNMG 120408-PM", key=k("gereedschap")
        ).strip()
    with kol2:
        houder = st.text_input(
            "Type houder", placeholder="PCLNR 2525M12", key=k("houder")
        ).strip()
    omschrijving = st.text_input("Omschrijving", key=k("omschrijving")).strip()

    kol1, kol2 = st.columns(2)
    with kol1:
        operator = keuze_met_nieuw(
            "Operator", op.unieke_waarden(tests, "operator"), "operator", "Naam operator"
        )
    with kol2:
        verkoper = keuze_met_nieuw(
            "Verkoper (salesman)", op.unieke_waarden(tests, "verkoper"),
            "verkoper", "Naam verkoper",
        )

    # ---------------- Rekenvelden ----------------
    st.subheader("Snijgegevens")
    st.caption("Alle velden zijn optioneel. Hoe meer je invult, hoe meer de app uitrekent.")
    waarden = {}
    if bewerking == "Vertanden":
        waarden["vertand_product"] = st.selectbox(
            "Product", list(bk.VERTAND_PRODUCTEN), index=None, placeholder="Kies...",
            key=k("product"), help="Bepaalt wat L is: tandwiel = productdikte, "
            "worm = vertandlengte, wormwiel = radiale inloopafstand.")
    velden = kz.velden_voor({"bewerking": bewerking, "soort_bewerking": soort, **waarden})
    if soort == "Insteken":
        st.caption("Insteken: vul de insteekdiepte en de breedte van de steekplaat in. "
                   "De tijd is één insteek tot de diepte; is de groef breder dan de "
                   "steekplaat, gebruik dan de gemeten cyclustijd.")
    elif soort == "Spiebaansteken":
        st.caption(f"Spiebaansteken met 2:1 houder: slagen per minuut = ingaand toerental "
                   f"x 2. Slaglengte is altijd {bk.SLAGLENGTE_SPIEBAAN} mm. De voeding "
                   "brengt de beitel op diepte.")
    elif bewerking == "Vertanden":
        st.caption("Tijd = L / (fz x z x n). Spaanvolume Q wordt niet berekend.")
    # Snijgegevens van de gekozen benchmark (keuze staat onderaan bij Benchmark)
    gekozen_bm = st.session_state.get(k("vergelijk"))
    if (gekozen_bm and gekozen_bm in op.benchmarks(tests, bewerking, soort=soort)
            and not st.session_state.get(k("benchmark"))):
        regels = [f"{label}: **{toon_getal(bk.getal(gekozen_bm.get(veld)), '', DECIMALEN[opmaak])}**"
                  for veld, label, _, opmaak in velden
                  if bk.getal(gekozen_bm.get(veld)) is not None]
        if regels:
            st.info(f"Ter vergelijking, benchmark {op.benchmark_label(gekozen_bm)}:  \n"
                    + " · ".join(regels))
    else:
        st.caption("Kies onderaan een benchmark om hier zijn snijgegevens te zien.")
    wijze = bk.rekenwijze({"bewerking": bewerking, "soort_bewerking": soort})
    meer_snedes = wijze in ("draaien", "frezen") and st.toggle(
        "Meerdere snedes (afgelegde weg uitrekenen)", key=k("meer_snedes"),
        help="Vul per snede de lengte en de snedediepte ap in.")
    if meer_snedes:
        # ap en L komen uit de snedes hieronder
        velden = [v for v in velden if v[0] not in ("snedediepte_ap", "snijlengte")]
    for i in range(0, len(velden), 2):
        kolommen = st.columns(2)
        for kolom, (veld, label, stap, opmaak) in zip(kolommen, velden[i:i + 2]):
            with kolom:
                waarden[veld] = getalveld(label, veld, stap, opmaak)
    if meer_snedes:
        waarden["snedes"] = snedes_invoer()
        waarden["snijlengte"] = sum(s["lengte"] for s in waarden["snedes"]) or None
        snedes_samenvatting({"bewerking": bewerking, "soort_bewerking": soort, **waarden})
    if wijze == "spiebaan":
        spiebaan_samenvatting(bk.spiebaan_overzicht(waarden))

    # ---------------- Extra parameters ----------------
    st.subheader("Extra parameters")
    extra = {}
    params = op.parameters_voor(bewerking)
    if not params:
        st.caption("Nog geen extra parameters voor deze bewerking.")
    for i in range(0, len(params), 2):
        kolommen = st.columns(2)
        for kolom, p in zip(kolommen, params[i:i + 2]):
            with kolom:
                label = f"{p['naam']} ({p['eenheid']})" if p.get("eenheid") else p["naam"]
                waarde = st.text_input(label, key=k(f"param_{p['id']}")).strip()
                if waarde:
                    extra[p["naam"]] = waarde

    with st.expander("+ Parameter toevoegen"):
        kol1, kol2 = st.columns(2)
        with kol1:
            nieuwe_naam = st.text_input("Naam", placeholder="Koelmiddeldruk", key="gt_nieuwe_param")
        with kol2:
            nieuwe_eenheid = st.text_input("Eenheid", placeholder="bar", key="gt_nieuwe_eenheid")
        if st.button(f"Toevoegen aan {bewerking}"):
            if not nieuwe_naam.strip():
                st.error("Vul een naam in.")
            elif any(p["naam"].lower() == nieuwe_naam.strip().lower() for p in params):
                st.error("Deze parameter bestaat al.")
            else:
                op.voeg_parameter_toe(bewerking, nieuwe_naam, nieuwe_eenheid)
                st.rerun()

    # ---------------- Resultaten ----------------
    st.subheader("Resultaten")
    kol1, kol2 = st.columns(2)
    with kol1:
        standtijd = st.number_input(
            "Standtijd per snijkant", value=None, min_value=0.0, step=1.0,
            format="%.0f", key=k("standtijd"),
        )
    with kol2:
        standtijd_eenheid = st.radio(
            "Eenheid standtijd", ["stuks", "minuten"], horizontal=True, key=k("eenheid")
        )
    kol1, kol2 = st.columns(2)
    with kol1:
        aantal_snijkanten = st.number_input(
            "Aantal snijkanten", value=1, min_value=1, step=1, key=k("snijkanten")
        )
    with kol2:
        prijs = st.number_input(
            "Prijs gereedschap (€)", value=None, min_value=0.0, step=0.5,
            format="%.2f", key=k("prijs"),
        )
    cyclustijd_sec = st.number_input(
        "Gemeten cyclustijd (sec per stuk)", value=None, min_value=0.0,
        step=1.0, format="%.1f", key=k("cyclus"),
    )
    opmerkingen = st.text_area("Opmerkingen (spaanvorming, slijtage, geluid...)", key=k("opm"))

    fotos = st.file_uploader(
        "Foto's van het gereedschap", type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True, key=k("fotos"),
    )

    # ---------------- Live berekening ----------------
    test = {
        "bewerking": bewerking,
        "soort_bewerking": soort,
        **waarden,
        "standtijd": standtijd,
        "standtijd_eenheid": standtijd_eenheid,
        "aantal_snijkanten": aantal_snijkanten,
        "prijs": prijs,
        "cyclustijd_sec": cyclustijd_sec,
        "seriegrootte": seriegrootte,
    }

    # ---------------- Benchmark ----------------
    st.subheader("Benchmark")
    maak_benchmark = st.checkbox(
        "Dit is ons huidige gereedschap (benchmark)", key=k("benchmark"),
        help="Andere tests kunnen dan met deze test vergeleken worden.",
    )
    bm = None
    if not maak_benchmark:
        keuzes = op.benchmarks(tests, bewerking, soort=soort)
        if keuzes:
            bm = st.selectbox(
                "Vergelijk met benchmark", [None] + keuzes,
                format_func=benchmark_tekst, key=k("vergelijk"),
            )
        else:
            st.caption(f"Nog geen benchmark voor {soort or bewerking}.")

    st.subheader("Berekening")

    berekeningen = [
        ("Bewerkingstijd", bk.bewerkingstijd_sec, "sec", 1, "inverse"),
        ("Spaanvolume Q", bk.spaanvolume_q, "cm³/min", 1, "normal"),
        ("Kosten per stuk", bk.kosten_per_stuk, "€", 3, "inverse"),
        ("Prijs per serie", bk.kosten_per_serie, "€", 2, "inverse"),
    ]
    for i in range(0, len(berekeningen), 2):
        kolommen = st.columns(2)
        for kolom, (label, functie, eenheid, dec, kleur) in zip(kolommen, berekeningen[i:i + 2]):
            with kolom:
                waarde = functie(test)
                if functie is bk.kosten_per_serie:
                    # Verschil in euro, bij dezelfde seriegrootte als deze test
                    delta = verschil_euro(bk.verschil_per_serie(test, bm)) if bm else None
                else:
                    delta = verschil(waarde, functie(bm)) if bm else None
                st.metric(label, toon_getal(waarde, eenheid, dec), delta=delta, delta_color=kleur)

    # ---------------- Opslaan ----------------
    st.divider()
    if st.button("Test opslaan", type="primary", width="stretch"):
        if not soort:
            st.error("Kies de soort bewerking.")
        elif not leverancier:
            st.error("Kies of vul een leverancier in.")
        elif not (gereedschap or gereedschap_type):
            st.error("Vul het type gereedschap of de gereedschapscode in.")
        else:
            with st.spinner("Opslaan..."):
                if leverancier not in namen_lev:
                    op.voeg_leverancier_toe(leverancier)
                foto_paden = op.upload_fotos(fotos or [])
                rij = {
                    **test,
                    "datum": datum.isoformat(),
                    "artikelnummer": artikelnummer,
                    "bewerkingsplaats": bewerkingsplaats,
                    "leverancier": leverancier,
                    "gereedschap_type": gereedschap_type,
                    "gereedschap": gereedschap,
                    "omschrijving": omschrijving,
                    "houder": houder,
                    "operator": operator,
                    "verkoper": verkoper,
                    "parameters": extra,
                    "materiaal": materiaal,
                    "opmerkingen": opmerkingen,
                    "fotos": foto_paden,
                    "is_benchmark": maak_benchmark,
                    "benchmark_id": bm["id"] if bm else None,
                }
                if st.session_state.get("gt_barcode_laatste"):  # gescande barcode bij deze test
                    rij["barcode"] = st.session_state["gt_barcode_laatste"]
                elif st.session_state.get(k("cat_bar")):  # barcode (EAN) uit de catalogus
                    rij["barcode"] = st.session_state[k("cat_bar")]
                opgeslagen = op.bewaar_test(rij)
            vervangen = op.maak_enige_benchmark(opgeslagen, tests) if maak_benchmark and opgeslagen else []
            barcode_vergeten("gt_barcode")
            st.session_state.gt_nr += 1
            st.session_state.gt_melding = ("Test opgeslagen." + op.melding_vervangen(vervangen)) if vervangen else True
            st.rerun()

# =====================================================================
# Tabblad: Overzicht
# =====================================================================
def wis_filters():
    for veld, _ in ov.FILTERS:
        st.session_state[f"gt_filter_{veld}"] = []


def score_stijl(hoger_beter):
    """Groen als beter dan de benchmark, rood als slechter (0% = geen kleur)."""
    richting = "true" if hoger_beter else "false"
    return JsCode(
        "function(p) { if (p.value == null || Math.round(p.value) == 0) return null;"
        f" var beter = (p.value > 0) == {richting};"
        " return {color: beter ? '#1a7f37' : '#D0323A', fontWeight: '600'}; }"
    )


# Tekst verticaal in het midden van de (hogere) regels
TABEL_MIDDEN = {
    **TABEL_CSS,
    ".ag-cell": {"display": "flex", "align-items": "center"},
    ".ag-right-aligned-cell": {"justify-content": "flex-end"},
}

PROCENT = JsCode(
    "function(p) { if (p.value == null) return '';"
    " var r = Math.round(p.value); return (r > 0 ? '+' : '') + r + '%'; }"
)


def getal(decimalen):
    return JsCode(
        "function(p) { return p.value == null ? '' : p.value.toLocaleString('nl-NL',"
        f" {{minimumFractionDigits: {decimalen}, maximumFractionDigits: {decimalen}}}); }}"
    )


# Leverancier met klein logo ervoor (logo-link staat in de verborgen kolom "logo")
LEVERANCIER_MET_LOGO = JsCode("""
class LeverancierMetLogo {
  init(p) {
    this.vak = document.createElement('span');
    this.vak.style.display = 'flex'; this.vak.style.alignItems = 'center';
    this.vak.style.gap = '6px';
    if (p.data && p.data.logo) {
      var img = document.createElement('img');
      img.src = p.data.logo; img.alt = '';
      img.style.height = '20px'; img.style.maxWidth = '44px';
      img.style.objectFit = 'contain';
      this.vak.appendChild(img);
    }
    var naam = document.createElement('span');
    naam.textContent = p.value == null ? '' : p.value;
    this.vak.appendChild(naam);
  }
  getGui() { return this.vak; }
  refresh() { return false; }
}
""")

DATUM = JsCode(
    "function(p) { if (!p.value) return '';"
    " var d = String(p.value).substring(0, 10).split('-');"
    " return d.length == 3 ? d[2] + '-' + d[1] + '-' + d[0] : p.value; }"
)


with tab_overzicht:
    if not tests:
        st.info("Nog geen tests opgeslagen.")
    else:
        # ---------------- Filters ----------------
        gekozen = {veld: st.session_state.get(f"gt_filter_{veld}", [])
                   for veld, _ in ov.FILTERS}
        aantal_actief = sum(1 for w in gekozen.values() if w)
        # Vaste titel: een andere titel zou het blok na elke keuze dichtklappen
        with st.expander("Filters", expanded=False):
            kolommen = st.columns(2)
            for i, (veld, label) in enumerate(ov.FILTERS):
                with kolommen[i % 2]:
                    st.multiselect(
                        label, ov.filter_opties(tests, veld),
                        placeholder="Alle", key=f"gt_filter_{veld}",
                    )
            st.button("Wis filters", on_click=wis_filters, disabled=not aantal_actief)

        zichtbaar = ov.filter_tests(tests, gekozen)
        actief = f" ({aantal_actief} filter{'s' if aantal_actief > 1 else ''} actief)" \
            if aantal_actief else ""
        st.caption(
            f"{len(zichtbaar)} van {len(tests)} tests{actief} · Tik op een regel voor alle "
            "gegevens, foto's en de benchmark. % = verschil met de benchmark: "
            "groen = beter, rood = slechter."
        )

        if not zichtbaar:
            st.info("Geen tests met deze filters.")
        else:
            st.download_button(
                "Excel downloaden" + (" (gefilterd)" if aantal_actief else ""),
                icon=":material/download:",
                data=ex.excel_bestand(zichtbaar, tests),
                file_name=f"gereedschap_testen_{dt.date.today().isoformat()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                on_click="ignore", key="gt_excel",
            )
            df = pd.DataFrame(ov.tabel_regels(zichtbaar, tests))
            df["logo"] = df["leverancier"].map(op.logo_links()).fillna("")

            opties = GridOptionsBuilder.from_dataframe(df)
            opties.configure_default_column(
                sortable=True, resizable=True, filter=False, suppressSizeToFit=True
            )
            opties.configure_selection("single", use_checkbox=False)
            opties.configure_column("id", hide=True)
            opties.configure_column("logo", hide=True)
            # Leverancier staat vast links: blijft zichtbaar als je opzij schuift
            opties.configure_column(
                "leverancier", header_name="Leverancier", pinned="left",
                width=165, minWidth=120, cellRenderer=LEVERANCIER_MET_LOGO,
                cellStyle={"color": "#1a4fa3", "textDecoration": "underline",
                           "fontWeight": "500"},
            )
            opties.configure_column("gereedschap", header_name="Gereedschap", width=170)
            opties.configure_column("benchmark", header_name="BM", width=62,
                                    headerTooltip="Benchmark (huidig gereedschap)",
                                    cellStyle={"textAlign": "center"})
            for naam, _, hoger_beter in bk.SCORE_KOLOMMEN:
                opties.configure_column(
                    ov.SCORE_VELDEN[naam], header_name=f"{naam} %",
                    headerTooltip=f"{naam}: verschil met de benchmark in %",
                    width=135 if naam == "Kosten/stuk" else 112, type=["numericColumn"],
                    valueFormatter=PROCENT, cellStyle=score_stijl(hoger_beter),
                )
            opties.configure_column("bewerking", header_name="Bewerking", width=115)
            opties.configure_column("soort", header_name="Soort", width=125)
            opties.configure_column("artikelnummer", header_name="Artikel", width=120)
            opties.configure_column("datum", header_name="Datum", width=115,
                                    valueFormatter=DATUM)
            opties.configure_column("gereedschap_type", header_name="Type", width=130)
            opties.configure_column("operator", header_name="Operator", width=120)
            opties.configure_column("materiaal", header_name="Materiaal", width=120)
            opties.configure_column("machine", header_name="Machine", width=130)
            opties.configure_column("vergeleken_met", header_name="Vergeleken met",
                                    width=260)
            for veld, kop_naam, dec in [
                ("stuks_per_snijkant", "Stuks/snijkant", 0),
                ("tijd_sec", "Tijd (sec)", 1),
                ("q", "Q (cm³/min)", 1),
                ("kosten_per_stuk", "Kosten/stuk (€)", 3),
                ("seriegrootte", "Serie (stuks)", 0),
                ("kosten_per_serie", "Prijs/serie (€)", 2),
            ]:
                opties.configure_column(veld, header_name=kop_naam, width=135,
                                        type=["numericColumn"], valueFormatter=getal(dec))
            opties.configure_grid_options(
                rowStyle={"cursor": "pointer"},
                suppressCellFocus=True,
                rowHeight=RIJ_HOOGTE,
                headerHeight=RIJ_HOOGTE,
                alwaysShowHorizontalScroll=True,
            )

            antwoord = AgGrid(
                df,
                gridOptions=opties.build(),
                height=min(560, RIJ_HOOGTE * (len(df) + 1) + 20),
                update_mode=GridUpdateMode.SELECTION_CHANGED,
                columns_auto_size_mode=ColumnsAutoSizeMode.NO_AUTOSIZE,
                fit_columns_on_grid_load=False,
                allow_unsafe_jscode=True,
                theme="streamlit",
                custom_css=TABEL_MIDDEN,
                # Nieuwe sleutel bij andere filters: AgGrid geeft anders een fout
                # als het aantal regels verandert
                key=f"gt_grid_{st.session_state.gt_tabel_nr}_{hash(tuple(df['id']))}",
            )

            # Klik op een regel: venster met alle gegevens
            selectie = antwoord.selected_rows
            regel = None
            if isinstance(selectie, pd.DataFrame) and not selectie.empty:
                regel = selectie.iloc[0].to_dict()
            elif isinstance(selectie, list) and selectie:
                regel = selectie[0]
            if regel:
                st.session_state.gt_tabel_nr += 1
                gekozen_test = next(
                    (t for t in tests if str(t.get("id")) == str(regel.get("id"))), None
                )
                if gekozen_test:
                    test_details(gekozen_test, tests)

# =====================================================================
# Tabblad: Grafiek (tests naast hun benchmark)
# =====================================================================
KLEUR_STATUS = {
    gr.BENCHMARK: "#6B6B70",   # grijs: de vergelijkingsbasis
    gr.BETER: "#1a7f37",       # zelfde groen als in het overzicht
    gr.SLECHTER: "#D0323A",    # zelfde rood als in het overzicht
    gr.GELIJK: "#A3A3A8",      # lichtgrijs: 0% of niet te vergelijken
}


def legenda():
    blokjes = " &nbsp; ".join(
        f'<span style="display:inline-block;width:10px;height:10px;border-radius:2px;'
        f'background:{kleur};margin-right:4px"></span>{naam}'
        for naam, kleur in KLEUR_STATUS.items()
    )
    st.markdown(f'<div style="font-size:0.85rem;color:#555">{blokjes}</div>',
                unsafe_allow_html=True)


def balkgrafiek(regels, decimalen):
    """Liggende balken: één per test, benchmark bovenaan; eigen schaal per meting."""
    df = pd.DataFrame(regels)
    hoogste = df["waarde"].max() or 1
    basis = alt.Chart(df).encode(
        y=alt.Y("naam:N", sort=alt.EncodingSortField(field="volgorde", op="min"), title=None,
                axis=alt.Axis(labelLimit=130, domain=False, ticks=False, labelPadding=6)),
        x=alt.X("waarde:Q", title=None,
                # Ruimte rechts voor het label bij de balk
                scale=alt.Scale(domain=[0, hoogste * 1.55], nice=False),
                axis=alt.Axis(grid=True, gridColor="#EDEDED", domain=False, ticks=False,
                              tickCount=4, labelColor="#666",
                              # Nederlandse notatie: komma als decimaalteken
                              labelExpr=f"replace(format(datum.value, '.{decimalen}~f'), '.', ',')")),
        tooltip=[
            alt.Tooltip("gereedschap:N", title="Test"),
            alt.Tooltip("tekst:N", title="Waarde"),
            alt.Tooltip("label:N", title="T.o.v. benchmark"),
        ],
    )
    balken = basis.mark_bar(size=18, cornerRadiusEnd=4).encode(
        color=alt.Color("status:N", legend=None, scale=alt.Scale(
            domain=list(KLEUR_STATUS), range=list(KLEUR_STATUS.values()))),
    )
    labels = basis.mark_text(align="left", dx=6, fontSize=12, color="#212121").encode(
        text="label:N",
    )
    return (balken + labels).properties(height=34 * df["naam"].nunique() + 24) \
        .configure_view(stroke=None)


with tab_grafiek:
    alle_bm = op.benchmarks(tests)
    if not alle_bm:
        st.info("Nog geen benchmark. Maak eerst een test benchmark "
                "(bij Nieuwe test of in het Overzicht).")
    else:
        aantal = {bm["id"]: len(gr.vergeleken_tests(tests, bm)) for bm in alle_bm}
        # Standaard de benchmark met de meeste tests
        alle_bm.sort(key=lambda bm: -aantal[bm["id"]])
        gekozen_bm = st.selectbox(
            "Benchmark", alle_bm,
            format_func=lambda bm: f"{op.benchmark_label(bm)} · {aantal[bm['id']]} "
                                   f"test{'s' if aantal[bm['id']] != 1 else ''}",
            key="gt_grafiek_bm",
        )
        if not aantal[gekozen_bm["id"]]:
            st.info("Er zijn nog geen tests met deze benchmark vergeleken. Kies bij een test "
                    "\"Vergelijk met benchmark\".")
        else:
            st.caption("Elke balk is een test. Tik op een balk voor de waarde. "
                       "Beter of slechter is t.o.v. de benchmark.")
            legenda()
            regels = gr.grafiek_regels(tests, gekozen_bm)
            for meting, _, _, _, decimalen in gr.METINGEN:
                deel = [r for r in regels if r["meting"] == meting]
                st.markdown(f"**{meting}**")
                if len(deel) < 2:
                    st.caption("Niet genoeg gegevens ingevuld om te vergelijken.")
                else:
                    st.altair_chart(balkgrafiek(deel, decimalen), width="stretch")


# =====================================================================
# Tabblad: Instelblad (de benchmarks van een artikel, printbaar) + kopiëren naar ander artikel
# =====================================================================
def kopieer_knop(bm, artikelen):
    """Benchmark kopiëren naar een ander artikel: alleen gereedschap en snijgegevens."""
    with st.expander("Kopiëren naar ander artikel"):
        doel = st.selectbox(
            "Naar artikel", list(artikelen), index=None, placeholder="Typ om te zoeken...",
            format_func=lambda nr: f"{nr} - {artikelen[nr]}" if artikelen[nr] else nr,
            key=f"gt_kopie_doel_{bm['id']}",
        )
        st.caption("Alleen het gereedschap en de snijgegevens worden gekopieerd. Standtijd, "
                   "tijden, machine, serie en opmerkingen vul je daarna bij dat artikel zelf in "
                   "(Overzicht, tik op de nieuwe test).")
        if st.button("Kopiëren", key=f"gt_kopie_knop_{bm['id']}", disabled=not doel):
            if kosten_sleutel(doel) == kosten_sleutel(bm.get("artikelnummer")):
                st.error("Kies een ander artikel.")
            elif ib.bestaande_benchmark(tests, bm, doel):
                st.error(f"{doel} heeft al een benchmark voor {bm.get('soort_bewerking') or bm.get('bewerking')}. "
                         "Haal die eerst weg als benchmark (Overzicht) als je hem wilt vervangen.")
            else:
                op.bewaar_test({**ib.kopie_voor_artikel(bm, doel), "benchmark_id": None})
                st.session_state.gt_melding = (f"Benchmark gekopieerd naar {doel}. Vul de resultaten "
                                               "(standtijd e.d.) daar nog in.")
                st.rerun()


def kosten_sleutel(nr):
    from utils.gereedschap_kosten import artikel_sleutel
    return artikel_sleutel(nr)


with tab_instelblad:
    per_artikel = ib.artikelen_met_benchmark(tests)
    if not per_artikel:
        st.info("Nog geen benchmark met artikelnummer. Maak een test benchmark voor een artikel.")
    else:
        voorraad_ib, _ = laad_gegevens("voorraad")
        alle_artikelen = kz.f_artikelen(voorraad_ib)
        namen = {kosten_sleutel(nr): nr for nr in alle_artikelen}
        # Artikelnummer zoals het in de tests staat
        nummers = {kosten_sleutel(t.get("artikelnummer")): t.get("artikelnummer")
                   for lijst in per_artikel.values() for t in lijst}
        gekozen_nr = st.selectbox(
            "Artikel", sorted(nummers.values()), index=None, placeholder="Typ om te zoeken...",
            format_func=lambda nr: (f"{nr} - {alle_artikelen[namen[kosten_sleutel(nr)]]}"
                                    if kosten_sleutel(nr) in namen and alle_artikelen[namen[kosten_sleutel(nr)]]
                                    else nr),
            key="gt_instel_artikel",
        )
        if gekozen_nr:
            bms = ib.benchmarks_van(tests, gekozen_nr)
            oms = alle_artikelen.get(namen.get(kosten_sleutel(gekozen_nr), ""), "")
            st.download_button(
                "Instelblad als PDF", icon=":material/picture_as_pdf:",
                data=ib.pdf_instelblad(gekozen_nr, oms, bms),
                file_name=f"instelblad_{str(gekozen_nr).replace('/', '-').replace(' ', '_')}.pdf",
                mime="application/pdf", on_click="ignore", type="primary", key="gt_instel_pdf",
            )
            for bm in bms:
                st.subheader(f"{bm.get('bewerking') or ''} · {bm.get('soort_bewerking') or '-'}")
                for naam, regels in ib.instelregels(bm):
                    if regels:
                        st.markdown(f"**{naam}**")
                        st.markdown("\n".join(f"- **{a}:** {b}" for a, b in regels))
                kopieer_knop(bm, alle_artikelen)
