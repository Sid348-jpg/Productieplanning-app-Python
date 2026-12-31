# Wijzigen en verwijderen van een gereedschapstest (in het venster van een test).
# Mag iedere ingelogde gebruiker (sql/2026-12-gereedschap-iedereen-wijzigen.sql).
import datetime as dt

import pandas as pd
import streamlit as st

from utils import gereedschap_berekening as bk
from utils import gereedschap_keuzes as kz
from utils import gereedschap_opslag as op

# Tekstvelden: (veld, label)
HOOFDLETTER_VELDEN = ("artikelnummer", "gereedschap", "houder")

TEKSTVELDEN = [
    ("artikelnummer", "Artikelnummer"),
    ("bewerkingsplaats", "Machine"),
    ("materiaal", "Materiaal"),
    ("gereedschap_type", "Type gereedschap"),
    ("gereedschap", "Gereedschap / code"),
    ("houder", "Type houder"),
    ("operator", "Operator"),
    ("verkoper", "Verkoper"),
]


def _sleutel(veld, test):
    return f"gt_w_{veld}_{test['id']}"


def _datum(waarde):
    try:
        return dt.date.fromisoformat(str(waarde)[:10])
    except ValueError:
        return dt.date.today()


def _getal(test, veld, label, stap, opmaak):
    waarde = test.get(veld)
    if opmaak == "%d":
        return st.number_input(label, value=None if waarde is None else int(waarde),
                               min_value=0, step=1, key=_sleutel(veld, test))
    return st.number_input(label, value=None if waarde is None else float(waarde),
                           min_value=0.0, step=stap, format=opmaak, key=_sleutel(veld, test))


def _formulier(test):
    """Alle velden van de test om te wijzigen. Geeft (velden, nieuwe foto's,
    te verwijderen foto's) terug als op Opslaan is gedrukt, anders None."""
    bewerking = test.get("bewerking")
    st.caption(f"Bewerking: {bewerking} (niet te wijzigen).")
    soorten = bk.SOORTEN.get(bewerking, [])
    huidig = test.get("soort_bewerking")
    soort = st.selectbox(
        "Soort bewerking", soorten,
        index=soorten.index(huidig) if huidig in soorten else None,
        placeholder="Kies...", key=_sleutel("soort", test))
    product = None
    if bewerking == "Vertanden":
        producten = list(bk.VERTAND_PRODUCTEN)
        oud_product = test.get("vertand_product")
        product = st.selectbox(
            "Product", producten,
            index=producten.index(oud_product) if oud_product in producten else None,
            placeholder="Kies...", key=_sleutel("product", test))
    with st.form(f"gt_wijzig_form_{test['id']}", border=False):
        velden = {"soort_bewerking": soort}
        if bewerking == "Vertanden":
            velden["vertand_product"] = product
        kol1, kol2 = st.columns(2)
        velden["datum"] = kol1.date_input("Datum", value=_datum(test.get("datum")),
                                          format="DD-MM-YYYY",
                                          key=_sleutel("datum", test)).isoformat()
        namen = [l["naam"] for l in op.laad_leveranciers()]
        if test.get("leverancier") and test["leverancier"] not in namen:
            namen.append(test["leverancier"])
        velden["leverancier"] = kol2.selectbox(
            "Leverancier", namen,
            index=namen.index(test["leverancier"]) if test.get("leverancier") in namen else None,
            key=_sleutel("leverancier", test))
        for i in range(0, len(TEKSTVELDEN), 2):
            kolommen = st.columns(2)
            for kolom, (veld, label) in zip(kolommen, TEKSTVELDEN[i:i + 2]):
                tekst = kolom.text_input(label, value=test.get(veld) or "",
                                         key=_sleutel(veld, test)).strip()
                velden[veld] = tekst.upper() if veld in HOOFDLETTER_VELDEN else tekst
        velden["seriegrootte"] = _getal(test, "seriegrootte", "Seriegrootte (stuks)", 1, "%d")

        st.markdown("**Snijgegevens**")
        snij = kz.velden_voor({"bewerking": bewerking, "soort_bewerking": soort,
                               "vertand_product": product})
        for i in range(0, len(snij), 2):
            kolommen = st.columns(2)
            for kolom, (veld, label, stap, opmaak) in zip(kolommen, snij[i:i + 2]):
                with kolom:
                    velden[veld] = _getal(test, veld, label, stap, opmaak)

        wijze = bk.rekenwijze({"bewerking": bewerking, "soort_bewerking": soort})
        if wijze in ("draaien", "frezen"):
            frezen = wijze == "frezen"
            st.caption(
                "Snedes (afgelegde weg). Laat leeg als je ap, ae en L hierboven gebruikt; met "
                "snedes tellen ap en L hierboven niet mee, en ae alleen als hij bij een snede leeg is."
                if frezen else
                "Snedes (afgelegde weg). Laat leeg als je ap en L hierboven gebruikt; "
                "met snedes tellen ap en L hierboven niet mee.")
            namen_snede = {"lengte": "Lengte (mm)", "ap": "ap (mm)"}
            if frezen:
                namen_snede["ae"] = "ae (mm)"
            oud = [{kop: bk.getal(r.get(veld)) for veld, kop in namen_snede.items()}
                   for r in (test.get("snedes") or [])]
            tabel = st.data_editor(
                pd.DataFrame(oud, columns=list(namen_snede.values()), dtype=float),
                num_rows="dynamic", hide_index=True, width="stretch",
                key=_sleutel("snedes", test))
            velden["snedes"] = [
                {veld: float(r[kop]) for veld, kop in namen_snede.items() if pd.notna(r[kop])}
                for _, r in tabel.iterrows()
                if pd.notna(r["Lengte (mm)"]) and pd.notna(r["ap (mm)"])
                and r["Lengte (mm)"] > 0 and r["ap (mm)"] > 0]
            if velden["snedes"]:
                velden["snijlengte"] = sum(r["lengte"] for r in velden["snedes"])

        st.markdown("**Resultaten**")
        kol1, kol2 = st.columns(2)
        with kol1:
            velden["standtijd"] = _getal(test, "standtijd", "Standtijd per snijkant", 1.0, "%.0f")
        with kol2:
            eenheden = ["stuks", "minuten"]
            velden["standtijd_eenheid"] = st.radio(
                "Eenheid standtijd", eenheden, horizontal=True,
                index=eenheden.index(test.get("standtijd_eenheid") or "stuks"),
                key=_sleutel("eenheid", test))
        kol1, kol2 = st.columns(2)
        with kol1:
            velden["aantal_snijkanten"] = _getal(test, "aantal_snijkanten",
                                                 "Aantal snijkanten", 1, "%d")
        with kol2:
            velden["prijs"] = _getal(test, "prijs", "Prijs per wisselplaat of frees (€)" if bewerking == "Frezen"
                                     else "Prijs gereedschap (€)", 0.5, "%.2f")
        if bewerking == "Frezen":
            velden["aantal_wisselplaten"] = _getal(test, "aantal_wisselplaten",
                                                   "Aantal wisselplaten in de body", 1, "%d")
            kol1, kol2 = st.columns(2)
            with kol1:
                velden["prijs_freesbody"] = _getal(test, "prijs_freesbody",
                                                   "Prijs freesbody (€)", 1.0, "%.2f")
            with kol2:
                velden["levensduur_freesbody"] = _getal(test, "levensduur_freesbody",
                                                        "Levensduur freesbody (stuks)", 1, "%d")
        velden["cyclustijd_sec"] = _getal(test, "cyclustijd_sec",
                                          "Gemeten cyclustijd (sec per stuk)", 1.0, "%.1f")
        velden["opmerkingen"] = st.text_area("Opmerkingen", value=test.get("opmerkingen") or "",
                                             key=_sleutel("opm", test))

        # Extra parameters: die van de bewerking plus oude die niet meer in de lijst staan
        oud = dict(test.get("parameters") or {})
        namen_par = [p["naam"] for p in op.parameters_voor(bewerking)]
        namen_par += [n for n in oud if n not in namen_par]
        if namen_par:
            st.markdown("**Extra parameters**")
        parameters = {}
        for naam in namen_par:
            waarde = st.text_input(naam, value=str(oud.get(naam, "")),
                                   key=_sleutel(f"par_{naam}", test)).strip()
            if waarde:
                parameters[naam] = waarde
        velden["parameters"] = parameters

        st.markdown("**Foto's**")
        weg = []
        if test.get("fotos"):
            weg = st.multiselect(
                "Foto's verwijderen", test["fotos"],
                format_func=lambda pad: f"Foto {test['fotos'].index(pad) + 1}",
                key=_sleutel("fotos_weg", test))
        nieuw = st.file_uploader("Foto's toevoegen", type=["jpg", "jpeg", "png", "webp"],
                                 accept_multiple_files=True, key=_sleutel("fotos_nieuw", test))
        opslaan = st.form_submit_button("Wijzigingen opslaan", type="primary", width="stretch")
    if not opslaan:
        return None
    return velden, nieuw or [], weg


def wijzigen(test):
    """Blok 'Wijzigen of verwijderen' onderaan het venster."""
    resultaat = _formulier(test)
    if resultaat:
        velden, nieuw, weg = resultaat
        if not velden.get("soort_bewerking"):
            st.error("Kies de soort bewerking.")
        elif not velden.get("leverancier"):
            st.error("Kies een leverancier.")
        elif not (velden.get("gereedschap") or velden.get("gereedschap_type")):
            st.error("Vul het type gereedschap of de gereedschapscode in.")
        else:
            fotos = [f for f in (test.get("fotos") or []) if f not in weg]
            velden["fotos"] = fotos + op.upload_fotos(nieuw)
            op.wijzig_test(test["id"], velden)
            op.verwijder_fotos(weg)
            vervangen = (op.maak_enige_benchmark({**test, **velden}, op.laad_tests())
                         if test.get("is_benchmark") else [])
            st.session_state.gt_melding = "Wijzigingen opgeslagen." + op.melding_vervangen(vervangen)
            st.rerun()

    st.divider()
    zeker = st.checkbox("Ja, deze test verwijderen", key=_sleutel("weg_zeker", test))
    if st.button("Test verwijderen", key=_sleutel("weg", test), disabled=not zeker):
        op.verwijder_test(test)
        st.session_state.gt_melding = "Test verwijderd."
        st.rerun()
