import datetime as dt

import altair as alt
import pandas as pd
import streamlit as st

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
from components.dashboard_iconen import icoon_img
from utils import kaart_stijl as ks
from utils.menu import pagina_kop

ks.pagina_stijl()
pagina_kop("paginas/gereedschap.py")

BEWERKINGEN = ["Draaien", "Frezen", "Vertanden"]
STANDAARD_TYPES = kz.STANDAARD_TYPES
NIEUW = "+ Nieuw..."
ZELF = "Zelf invullen..."

# Snijgegevens per soort bewerking staan in utils/gereedschap_keuzes.py
DECIMALEN = {"%d": 0, "%.0f": 0, "%.1f": 1, "%.2f": 2, "%.3f": 3}


# Teller: na opslaan krijgt het formulier nieuwe sleutels, zodat alles leeg wordt
if "gt_nr" not in st.session_state:
    st.session_state.gt_nr = 0


def k(naam):
    return f"gt_{naam}_{st.session_state.gt_nr}"


def hoofdletters(sleutel):
    """Maakt de ingevulde tekst direct hoofdletters."""
    st.session_state[sleutel] = str(st.session_state.get(sleutel) or "").upper()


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


def snedes_invoer(frezen=False):
    """Snedes invullen: per snede lengte en ap, bij frezen ook ae. Een nieuwe snede krijgt de
    waarden van de vorige, die je kunt aanpassen. Geeft de volledige snedes terug."""
    aantal_key = k("snedes_aantal")
    aantal = st.session_state.setdefault(aantal_key, 1)
    # (sleutel, veld in de database, label, stap, opmaak)
    velden = [("L", "lengte", "lengte", 1.0, "%.1f"), ("ap", "ap", "ap", 0.1, "%.2f")]
    if frezen:
        velden.append(("ae", "ae", "ae", 0.1, "%.2f"))
    snedes = []
    for i in range(aantal):
        snede = {}
        for kolom, (sleutel, veld, label, stap, opmaak) in zip(st.columns(len(velden)), velden):
            snede[veld] = kolom.number_input(
                f"Snede {i + 1}: {label} (mm)", value=None, min_value=0.0,
                step=stap, format=opmaak, key=k(f"snede_{sleutel}_{i}"))
        if snede["lengte"] and snede["ap"]:
            snedes.append({veld: w for veld, w in snede.items() if w})
    kol1, kol2 = st.columns(2)
    if kol1.button("+ Snede toevoegen", key=k("snede_plus"), width="stretch"):
        for sleutel, *_ in velden:
            st.session_state[k(f"snede_{sleutel}_{aantal}")] = st.session_state.get(
                k(f"snede_{sleutel}_{aantal - 1}"))
        st.session_state[aantal_key] = aantal + 1
        st.rerun()
    if kol2.button("Laatste snede weg", key=k("snede_min"), width="stretch",
                   disabled=aantal <= 1):
        for sleutel in ("L", "ap", "ae"):
            st.session_state.pop(k(f"snede_{sleutel}_{aantal - 1}"), None)
        st.session_state[aantal_key] = aantal - 1
        st.rerun()
    return snedes


def snedes_samenvatting(test):
    """Totale afgelegde weg en een tabel per snede."""
    regels = bk.snedes_overzicht(test)
    draaien = bk.rekenwijze(test) == "draaien"
    if not regels:
        st.caption(f"Vul per snede de lengte{' en ap' if draaien else ', ap en ae'} in.")
        return
    totaal = sum(r["lengte"] for r in regels)
    ap_totaal = sum(r["ap"] for r in regels)
    tekst = (f"**Afgelegde weg: {toon_getal(totaal, 'mm', 1)}** in {len(regels)} snede(s)")
    if draaien:  # bij frezen kunnen snedes naast elkaar liggen: ap optellen zegt dan niets
        tekst += f" · totale ap {toon_getal(ap_totaal, 'mm', 2)}"
    d = bk.getal(test.get("diameter"))
    if draaien and d:
        tekst += f" · diameter {toon_getal(d, '', 1)} → {toon_getal(d - 2 * ap_totaal, 'mm', 1)}"
    st.markdown(tekst)
    tabel = pd.DataFrame([{
        "Snede": i + 1, "Lengte (mm)": r["lengte"], "ap (mm)": r["ap"], "ae (mm)": r["ae"],
        "D (mm)": r["diameter"], "n (omw/min)": None if r["n"] is None else round(r["n"]),
        "Tijd (sec)": None if r["tijd"] is None else round(r["tijd"], 1),
        "Volume (cm³)": None if r["volume"] is None else round(r["volume"], 1),
    } for i, r in enumerate(regels)])
    tabel = tabel.drop(columns=["ae (mm)", "Volume (cm³)"] if draaien else ["D (mm)", "n (omw/min)"])
    st.dataframe(tabel, hide_index=True, width="stretch")


def spiebaan_samenvatting(info):
    """Slagen per minuut, aantal slagen en snedediepte per slag."""
    st.markdown(
        f"Slaglengte **{info['slaglengte']} mm** · slagen per minuut "
        f"**{toon_getal(info['slagen_per_min'], '', 0)}** · aantal slagen "
        f"**{toon_getal(info['aantal_slagen'], '', 0)}** · snedediepte per slag "
        f"**{toon_getal(info['diepte_per_slag'], 'mm', 3)}**")


def stap_kop(nummer, titel, uitleg):
    """Kop van een genummerde kaart in het formulier (rond rood nummer, titel en uitleg)."""
    st.html(
        "<div class='ks-kaartkop'><span class='ks-stapnr'>" + str(nummer) + "</span><div>"
        f"<div class='ks-titel'>{ks.e(titel)}</div><div class='ks-sub'>{ks.e(uitleg)}</div></div></div>"
    )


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
    with st.container(key="ks_kaart_gt_zoek"):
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

    with st.container(key="ks_kaart_gt_1"):
        stap_kop(1, "Algemeen", "Wat, waar en met welk gereedschap")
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
            artikelnummer = st.text_input("Artikelnummer", key=k("artikel"),
                                          on_change=hoofdletters, args=(k("artikel"),)).strip().upper()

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
                "Gereedschap / code", placeholder="CNMG 120408-PM", key=k("gereedschap"),
                on_change=hoofdletters, args=(k("gereedschap"),),
            ).strip().upper()
        with kol2:
            houder = st.text_input(
                "Type houder", placeholder="PCLNR 2525M12", key=k("houder"),
                on_change=hoofdletters, args=(k("houder"),),
            ).strip().upper()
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

    with st.container(key="ks_kaart_gt_2"):
        stap_kop(2, "Snijgegevens", "Alle velden zijn optioneel. Hoe meer je invult, hoe meer de app uitrekent.")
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
            help="Vul per snede de lengte en de snedediepte ap in, bij frezen ook de snedebreedte ae.")
        if meer_snedes:
            # ap, ae en L komen uit de snedes hieronder
            velden = [v for v in velden if v[0] not in kz.SNEDE_VELDEN]
        for i in range(0, len(velden), 2):
            kolommen = st.columns(2)
            for kolom, (veld, label, stap, opmaak) in zip(kolommen, velden[i:i + 2]):
                with kolom:
                    waarden[veld] = getalveld(label, veld, stap, opmaak)
        if meer_snedes:
            waarden["snedes"] = snedes_invoer(wijze == "frezen")
            waarden["snijlengte"] = sum(s["lengte"] for s in waarden["snedes"]) or None
            snedes_samenvatting({"bewerking": bewerking, "soort_bewerking": soort, **waarden})
        if wijze == "spiebaan":
            spiebaan_samenvatting(bk.spiebaan_overzicht(waarden))

    with st.container(key="ks_kaart_gt_3"):
        stap_kop(3, "Extra parameters", "Eigen velden per bewerking (Beheer)")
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

    with st.container(key="ks_kaart_gt_4"):
        stap_kop(4, "Resultaten", "Wat de test opleverde")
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
                "Prijs per wisselplaat of frees (€)" if bewerking == "Frezen"
                else "Prijs gereedschap (€)", value=None, min_value=0.0, step=0.5,
                format="%.2f", key=k("prijs"),
            )
        body = {}
        if bewerking == "Frezen":
            body["aantal_wisselplaten"] = st.number_input(
                "Aantal wisselplaten in de body", value=1, min_value=1, step=1, key=k("platen"),
                help="Bij een volhardmetalen frees: 1.")
            kol1, kol2 = st.columns(2)
            with kol1:
                body["prijs_freesbody"] = getalveld("Prijs freesbody (€)", "prijs_body", 1.0, "%.2f")
            with kol2:
                body["levensduur_freesbody"] = getalveld(
                    "Levensduur freesbody (stuks)", "levensduur_body", 1, "%d")
            if bool(body["prijs_freesbody"]) != bool(body["levensduur_freesbody"]):
                st.caption(":orange[De freesbody telt pas mee als prijs én levensduur zijn ingevuld.]")
            else:
                st.caption("Freesbody leeg laten bij een volhardmetalen frees of als je hem "
                           "niet wilt meetellen.")
        cyclustijd_sec = st.number_input(
            "Gemeten cyclustijd (sec per stuk)", value=None, min_value=0.0,
            step=1.0, format="%.1f", key=k("cyclus"),
        )
        opmerkingen = st.text_area("Opmerkingen (spaanvorming, slijtage, geluid...)", key=k("opm"))

        fotos = st.file_uploader(
            "Foto's van het gereedschap", type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True, key=k("fotos"),
        )

        test = {
            "bewerking": bewerking,
            "soort_bewerking": soort,
            **waarden,
            "standtijd": standtijd,
            "standtijd_eenheid": standtijd_eenheid,
            "aantal_snijkanten": aantal_snijkanten,
            "prijs": prijs,
            **body,
            "cyclustijd_sec": cyclustijd_sec,
            "seriegrootte": seriegrootte,
        }

    with st.container(key="ks_kaart_gt_5"):
        stap_kop(5, "Benchmark", "Waarmee vergelijk je deze test?")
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

    with st.container(key="ks_kaart_gt_6"):
        stap_kop(6, "Berekening", "Rekent mee terwijl je invult · groen = beter, rood = slechter dan de benchmark")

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
                    if functie is bk.kosten_per_stuk and waarde is not None and bk.body_per_stuk(test):
                        st.caption(f"gereedschap {toon_getal(bk.platen_per_stuk(test), '€', 3)} + "
                                   f"freesbody {toon_getal(bk.body_per_stuk(test), '€', 3)}")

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
            f"{len(zichtbaar)} van {len(tests)} tests{actief} · Tik op een test voor alle "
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
            st.html(ks.legenda([(ks.GROEN, "beter dan de benchmark"),
                                (ks.ROOD, "slechter dan de benchmark")]))
            logos = op.logo_links()
            for bm, groep_tests in ov.groepen(zichtbaar, tests):
                titel, sub = ov.groep_titel(bm)
                sleutel = bm.get("id") if bm else ov.ZONDER_BENCHMARK
                with st.container(key=f"ks_kaart_gt_bm_{sleutel}"):
                    st.html(ks.kaartkop(titel, ks.e(sub), icoon_img("gereedschap", 70), klein=True))
                    for t in groep_tests:
                        tegel = ov.test_tegel(t, tests, logos.get(t.get("leverancier")))
                        # Tik op een test: venster met alle gegevens, foto's en de benchmark
                        if ks.klik_tegel(f"gt_{t.get('id')}", tegel):
                            test_details(t, tests)

# =====================================================================
# Tabblad: Grafiek (tests naast hun benchmark)
# =====================================================================
KLEUR_STATUS = {
    gr.BENCHMARK: "#212121",   # zwart: de vergelijkingsbasis (zoals in het overzicht)
    gr.BETER: "#1a7f37",       # zelfde groen als in het overzicht
    gr.SLECHTER: "#D0323A",    # zelfde rood als in het overzicht
    gr.GELIJK: "#A3A3A8",      # lichtgrijs: 0% of niet te vergelijken
}


def legenda():
    st.html(ks.legenda([(kleur, naam) for naam, kleur in KLEUR_STATUS.items()]))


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
            kolommen = st.columns(2)
            for i, (meting, _, _, _, decimalen) in enumerate(gr.METINGEN):
                deel = [r for r in regels if r["meting"] == meting]
                with kolommen[i % 2].container(key=f"ks_kaart_gt_grafiek_{i}"):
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
                blokken = "".join(
                    f"<div class='ks-blok'><div class='ks-bloktitel'>{ks.e(naam)}</div><div class='ks-kv'>"
                    + "".join(f"<span>{ks.e(a)}</span><b>{ks.e(b)}</b>" for a, b in regels)
                    + "</div></div>"
                    for naam, regels in ib.instelregels(bm) if regels
                )
                with st.container(key=f"ks_kaart_gt_instel_{bm['id']}"):
                    st.html(
                        ks.kaartkop(
                            f"{bm.get('bewerking') or ''} · {bm.get('soort_bewerking') or '-'}",
                            ks.e(f"Benchmark: {op.benchmark_label(bm)}"),
                            icoon_img("gereedschap", 70), klein=True,
                        )
                        + f"<div class='ks-raster' style='margin-bottom:10px'>{blokken}</div>"
                    )
                    kopieer_knop(bm, alle_artikelen)
