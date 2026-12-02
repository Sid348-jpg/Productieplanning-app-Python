import datetime as dt

import pandas as pd
import streamlit as st

from utils import gereedschap_berekening as bk
from utils import gereedschap_opslag as op

st.title("Gereedschap testen")

BEWERKINGEN = ["Draaien", "Frezen", "Vertanden"]
STANDAARD_TYPES = [
    "Wisselplaat", "VHM frees", "VHM boor",
    "Wisselpuntboor", "Tap", "Draadfrees",
]
NIEUW = "+ Nieuw..."
ZELF = "Zelf invullen..."

# Rekenvelden per bewerking: (kolom, label, stap, opmaak)
VELDEN = {
    "Draaien": [
        ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f"),
        ("voeding_f", "Voeding f (mm/omw)", 0.01, "%.3f"),
        ("snedediepte_ap", "Snedediepte ap (mm)", 0.1, "%.2f"),
        ("diameter", "Werkstukdiameter D (mm)", 1.0, "%.1f"),
        ("snijlengte", "Snijlengte L (mm)", 1.0, "%.1f"),
    ],
    "Frezen": [
        ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f"),
        ("voeding_fz", "Voeding per tand fz (mm)", 0.01, "%.3f"),
        ("aantal_tanden", "Aantal tanden z", 1, "%d"),
        ("diameter", "Freesdiameter D (mm)", 1.0, "%.1f"),
        ("snedediepte_ap", "Snedediepte ap (mm)", 0.1, "%.2f"),
        ("snedebreedte_ae", "Snedebreedte ae (mm)", 0.1, "%.2f"),
        ("snijlengte", "Freesbaanlengte L (mm)", 1.0, "%.1f"),
    ],
    "Vertanden": [
        ("vc", "Snijsnelheid vc (m/min)", 5.0, "%.0f"),
        ("voeding_f", "Voeding (mm/omw)", 0.1, "%.2f"),
    ],
}

# Teller: na opslaan krijgt het formulier nieuwe sleutels, zodat alles leeg wordt
if "gt_nr" not in st.session_state:
    st.session_state.gt_nr = 0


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


def getalveld(label, sleutel, stap, opmaak):
    if opmaak == "%d":
        return st.number_input(label, value=None, min_value=0, step=1, key=k(sleutel))
    return st.number_input(
        label, value=None, min_value=0.0, step=stap, format=opmaak, key=k(sleutel)
    )


def toon_getal(waarde, eenheid, decimalen):
    if waarde is None:
        return "-"
    tekst = f"{waarde:,.{decimalen}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{tekst} {eenheid}".strip()


def benchmark_tekst(test):
    return "Geen benchmark" if test is None else op.benchmark_label(test)


def verschil(waarde, bm_waarde):
    pct = bk.verschil_procent(waarde, bm_waarde)
    if pct is None:
        return None
    return f"{pct:+.0f}% t.o.v. benchmark"


tests = op.laad_tests()

if st.session_state.pop("gt_melding", None):
    st.success("Test opgeslagen.")

tab_nieuw, tab_overzicht = st.tabs(["Nieuwe test", "Overzicht"])

# =====================================================================
# Tabblad: Nieuwe test
# =====================================================================
with tab_nieuw:
    st.subheader("Algemeen")
    kol1, kol2 = st.columns(2)
    with kol1:
        bewerking = st.selectbox("Bewerking", BEWERKINGEN, key=k("bewerking"))
    with kol2:
        datum = st.date_input("Datum", value=dt.date.today(), format="DD-MM-YYYY", key=k("datum"))

    kol1, kol2 = st.columns(2)
    with kol1:
        artikelnummer = st.text_input("Artikelnummer", key=k("artikel")).strip()
    with kol2:
        bewerkingsplaats = st.text_input("Bewerkingsplaats (machine)", key=k("plaats")).strip()

    # Leverancier met logo erachter
    namen_lev = [l["naam"] for l in op.laad_leveranciers()]
    kol_lev, kol_logo = st.columns([6, 1], vertical_alignment="bottom")
    with kol_lev:
        leverancier = keuze_met_nieuw(
            "Leverancier", namen_lev, "leverancier", "Naam nieuwe leverancier"
        )
    with kol_logo:
        link = op.logo_link(leverancier) if leverancier in namen_lev else None
        if link:
            st.image(link, width=48)

    # Type gereedschap
    eigen_types = [t for t in op.unieke_waarden(tests, "gereedschap_type")
                   if t not in STANDAARD_TYPES]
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
    velden = VELDEN[bewerking]
    for i in range(0, len(velden), 2):
        kolommen = st.columns(2)
        for kolom, (veld, label, stap, opmaak) in zip(kolommen, velden[i:i + 2]):
            with kolom:
                waarden[veld] = getalveld(label, veld, stap, opmaak)

    waarden["volume_per_stuk"] = st.number_input(
        "Volume per stuk (cm³) - alleen als je het zelf weet",
        value=None, min_value=0.0, step=1.0, format="%.1f", key=k("vps"),
    )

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
    kol1, kol2 = st.columns(2)
    with kol1:
        cyclustijd_sec = st.number_input(
            "Gemeten cyclustijd (sec per stuk)", value=None, min_value=0.0,
            step=1.0, format="%.1f", key=k("cyclus"),
        )
    with kol2:
        ruwheid_ra = st.number_input(
            "Ruwheid Ra (µm)", value=None, min_value=0.0, step=0.1,
            format="%.2f", key=k("ra"),
        )
    kwaliteit = st.selectbox(
        "Kwaliteit", ["Goed", "Voldoende", "Slecht"], index=None,
        placeholder="Kies...", key=k("kwaliteit"),
    )
    opmerkingen = st.text_area("Opmerkingen (spaanvorming, slijtage, geluid...)", key=k("opm"))

    fotos = st.file_uploader(
        "Foto's van het gereedschap", type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True, key=k("fotos"),
    )

    # ---------------- Live berekening ----------------
    test = {
        "bewerking": bewerking,
        **waarden,
        "standtijd": standtijd,
        "standtijd_eenheid": standtijd_eenheid,
        "aantal_snijkanten": aantal_snijkanten,
        "prijs": prijs,
        "cyclustijd_sec": cyclustijd_sec,
    }

    # ---------------- Benchmark ----------------
    st.subheader("Benchmark")
    maak_benchmark = st.checkbox(
        "Dit is ons huidige gereedschap (benchmark)", key=k("benchmark"),
        help="Andere tests kunnen dan met deze test vergeleken worden.",
    )
    bm = None
    if not maak_benchmark:
        keuzes = op.benchmarks(tests, bewerking)
        if keuzes:
            bm = st.selectbox(
                "Vergelijk met benchmark", [None] + keuzes,
                format_func=benchmark_tekst, key=k("vergelijk"),
            )
        else:
            st.caption(f"Nog geen benchmark voor {bewerking}.")

    st.subheader("Berekening")

    berekeningen = [
        ("Bewerkingstijd", bk.bewerkingstijd_sec, "sec", 1, "inverse"),
        ("Spaanvolume Q", bk.spaanvolume_q, "cm³/min", 1, "normal"),
        ("Volume per stuk", bk.volume_per_stuk, "cm³", 1, "normal"),
        ("Totaal volume per snijkant", bk.totaal_volume, "cm³", 0, "normal"),
        ("Kosten per stuk", bk.kosten_per_stuk, "€", 3, "inverse"),
    ]
    for i in range(0, len(berekeningen), 2):
        kolommen = st.columns(2)
        for kolom, (label, functie, eenheid, dec, kleur) in zip(kolommen, berekeningen[i:i + 2]):
            with kolom:
                waarde = functie(test)
                delta = verschil(waarde, functie(bm)) if bm else None
                st.metric(label, toon_getal(waarde, eenheid, dec), delta=delta, delta_color=kleur)

    # ---------------- Opslaan ----------------
    st.divider()
    if st.button("Test opslaan", type="primary", width="stretch"):
        if not leverancier:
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
                    "houder": houder,
                    "operator": operator,
                    "verkoper": verkoper,
                    "parameters": extra,
                    "ruwheid_ra": ruwheid_ra,
                    "kwaliteit": kwaliteit,
                    "opmerkingen": opmerkingen,
                    "fotos": foto_paden,
                    "is_benchmark": maak_benchmark,
                    "benchmark_id": bm["id"] if bm else None,
                }
                op.bewaar_test(rij)
            st.session_state.gt_nr += 1
            st.session_state.gt_melding = True
            st.rerun()

# =====================================================================
# Tabblad: Overzicht
# =====================================================================
with tab_overzicht:
    if not tests:
        st.info("Nog geen tests opgeslagen.")
    else:
        score_namen = [f"{naam} t.o.v. BM" for naam, _, _ in bk.SCORE_KOLOMMEN]
        regels, scores = [], []
        for t in tests:
            bm_t = op.benchmark_van(tests, t)
            regel = {
                "Datum": t.get("datum"),
                "Bewerking": t.get("bewerking"),
                "Benchmark": "✓" if t.get("is_benchmark") else "",
                "Leverancier": t.get("leverancier"),
                "Type": t.get("gereedschap_type"),
                "Gereedschap": t.get("gereedschap"),
                "Artikel": t.get("artikelnummer"),
                "Operator": t.get("operator"),
                "Vergeleken met": op.benchmark_label(bm_t) if bm_t else "",
            }
            scores.append(bk.score(t, bm_t))
            for naam, pct in scores[-1].items():
                regel[f"{naam} t.o.v. BM"] = "" if pct is None else f"{pct:+.0f}%"
            regel.update({
                "Standtijd": t.get("standtijd"),
                "Tijd (sec)": bk.bewerkingstijd_sec(t),
                "Q (cm³/min)": bk.spaanvolume_q(t),
                "Totaal volume (cm³)": bk.totaal_volume(t),
                "Kosten/stuk (€)": bk.kosten_per_stuk(t),
            })
            regels.append(regel)
        df = pd.DataFrame(regels)

        def kleur(kolom):
            naam = kolom.name.removesuffix(" t.o.v. BM")
            stijlen = []
            for s in scores:
                beter = bk.is_beter(naam, s[naam])
                stijlen.append(
                    "" if beter is None
                    else "color: #1a7f37; font-weight: 600" if beter
                    else "color: #D0323A; font-weight: 600"
                )
            return stijlen

        st.caption("Klik op een regel om de benchmark in te stellen. "
                   "Groen = beter dan de benchmark, rood = slechter.")
        keuze = st.dataframe(
            df.style.apply(kleur, subset=score_namen),
            hide_index=True, width="stretch",
            on_select="rerun", selection_mode="single-row", key="gt_overzicht",
            column_config={
                "Tijd (sec)": st.column_config.NumberColumn(format="%.1f"),
                "Q (cm³/min)": st.column_config.NumberColumn(format="%.1f"),
                "Totaal volume (cm³)": st.column_config.NumberColumn(format="%.0f"),
                "Kosten/stuk (€)": st.column_config.NumberColumn(format="%.3f"),
            },
        )

        rijen = keuze.selection.rows if keuze else []
        if rijen:
            gekozen = tests[rijen[0]]
            st.subheader(op.benchmark_label(gekozen))
            nu_benchmark = bool(gekozen.get("is_benchmark"))
            is_bm = st.toggle(
                "Dit is ons huidige gereedschap (benchmark)", value=nu_benchmark,
                key=f"gt_ov_bm_{gekozen['id']}",
            )
            if is_bm != nu_benchmark:
                op.zet_benchmark(gekozen["id"], is_bm)
                st.rerun()

            opties = op.benchmarks(tests, gekozen.get("bewerking"), behalve=gekozen["id"])
            huidig = op.benchmark_van(tests, gekozen)
            if huidig and huidig not in opties:
                opties.append(huidig)  # vergeleken met een test die geen benchmark meer is
            opties = [None] + opties
            nieuw_bm = st.selectbox(
                "Vergelijk met benchmark", opties,
                index=opties.index(huidig) if huidig else 0,
                format_func=benchmark_tekst,
                key=f"gt_ov_vergelijk_{gekozen['id']}",
            )
            nieuw_id = nieuw_bm["id"] if nieuw_bm else None
            if str(nieuw_id) != str(gekozen.get("benchmark_id")):
                op.zet_vergelijk_met(gekozen["id"], nieuw_id)
                st.rerun()
