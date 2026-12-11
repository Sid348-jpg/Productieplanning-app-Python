# Tabblad Catalogus op de pagina Beheer (alleen beheerder):
# prijslijst van een leverancier (Excel/CSV) importeren. Een nieuwe lijst werkt de prijzen bij.
import streamlit as st

from utils import gereedschap_catalogus as cat
from utils import gereedschap_opslag as op

NIEUW = "+ Nieuwe leverancier..."


def catalogus_tab():
    if st.session_state.get("melding_catalogus"):
        st.success(st.session_state.pop("melding_catalogus"))
    catalogus = op.laad_catalogus()
    st.caption(f"{len(catalogus)} artikelen in de catalogus. Iedereen ziet de catalogus bij "
               "Gereedschap test; alleen de beheerder importeert.")

    namen = sorted({c["leverancier"] for c in catalogus} | {l["naam"] for l in op.laad_leveranciers()})
    keuze = st.selectbox("Leverancier", namen + [NIEUW], index=None, placeholder="Kies...",
                         key="cat_lev",
                         help="Staat er in de lijst een merk-kolom, dan komt elke regel onder zijn "
                              "eigen merk; deze leverancier geldt dan alleen voor regels zonder merk.")
    leverancier = st.text_input("Naam leverancier", key="cat_lev_nieuw").strip() \
        if keuze == NIEUW else (keuze or "")
    bestand = st.file_uploader("Prijslijst (Excel of CSV)", type=["xlsx", "xls", "csv"],
                               key="cat_bestand")
    if not (bestand and leverancier):
        st.info("Kies een leverancier en een prijslijst.")
        return
    try:
        df = cat.lees_prijslijst(bestand.getvalue(), bestand.name)
    except Exception as fout:
        st.error(f"Het bestand kon niet gelezen worden: {fout}")
        return

    st.markdown("**Welke kolom is welke?** (automatisch gekozen, controleer ze)")
    gok = cat.raad_kolommen(list(df.columns))
    opties = [None] + list(df.columns)
    letters = {c: f"{cat.kolom_letter(i)} - {c}" for i, c in enumerate(df.columns)}
    kolommen = {}
    for veld in cat.VELDEN:
        kolommen[veld] = st.selectbox(
            cat.LABELS[veld] + (" (verplicht)" if veld == "code" else ""), opties,
            index=opties.index(gok[veld]) if gok[veld] in opties else 0,
            format_func=lambda c: "- niet in de lijst -" if c is None else letters[c],
            key=f"cat_kol_{veld}")
    if not kolommen["code"]:
        st.warning("Kies de kolom met de code.")
        return

    rijen, overgeslagen = cat.bouw_rijen(df, kolommen, leverancier, namen)
    nieuw, gewijzigd, gelijk = op.tel_wijzigingen(rijen, catalogus)
    st.dataframe(df.head(5), hide_index=True, width="stretch")
    st.write(f"**{len(rijen)} artikelen** gelezen: {nieuw} nieuw, {gewijzigd} met een andere prijs, "
             f"{gelijk} ongewijzigd." + (f" {overgeslagen} regel(s) zonder code overgeslagen."
                                         if overgeslagen else ""))
    if kolommen["merk"]:
        st.caption("Per merk: " + ", ".join(f"{naam} {aantal}" for naam, aantal
                                            in cat.per_leverancier(rijen).items()))
    if cat.lijkt_barcode(rijen):
        st.warning("De codes lijken barcodes (EAN). Kies bij Code de kolom met het bestelnummer "
                   "en bij Barcode / EAN de barcodekolom.")
    if kolommen["prijs"] and sum(r["prijs"] is None for r in rijen) > len(rijen) / 2:
        st.warning("De meeste prijzen konden niet gelezen worden. Is de prijskolom goed gekozen?")
    if st.button("Importeren", type="primary", disabled=not rijen, key="cat_import"):
        with st.spinner("Importeren..."):
            op.importeer_catalogus(rijen)
        st.session_state.melding_catalogus = (
            f"{leverancier if not kolommen['merk'] else 'Catalogus'}: {nieuw} nieuw, {gewijzigd} prijzen bijgewerkt. Tests met deze codes "
            "gebruiken meteen de nieuwe prijs.")
        st.rerun()
