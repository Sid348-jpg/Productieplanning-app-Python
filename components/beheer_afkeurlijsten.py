# Pagina Beheer, tabblad Importeren: de oude afkeurlijsten (Excel) inlezen
# in de aparte tabel afkeur_historie. Zie Skills/import-scrap-history-excel.md.
import pandas as pd
import streamlit as st

from utils.afkeur_historie import (
    LIJSTEN,
    aantal_per_lijst,
    bewaar_afkeur_historie,
    lees_afkeurlijst,
    lijst_uit_bestandsnaam,
    samenvatting,
)

LIJST_NAMEN = list(LIJSTEN)


def _datum(tekst):
    return pd.to_datetime(tekst).strftime("%d-%m-%Y") if tekst else "-"


def _een_bestand(bestand, nummer):
    """
    Eén geüpload bestand: lijst kiezen en controleren.
    Geeft (lijst, regels), of None als het bestand niet geïmporteerd kan worden.
    """
    st.markdown(f"**{bestand.name}**")
    voorstel = lijst_uit_bestandsnaam(bestand.name)
    lijst = st.selectbox(
        "Welke afkeurlijst is dit?",
        LIJST_NAMEN,
        index=LIJST_NAMEN.index(voorstel) if voorstel else None,
        placeholder="Kies de lijst",
        key=f"afkeurlijst_soort_{nummer}",
    )
    if lijst is None:
        st.warning("Kies eerst welke lijst dit is.")
        return None

    try:
        regels, jaar = lees_afkeurlijst(bestand.getvalue(), lijst, bestandsnaam=bestand.name)
    except Exception as fout:
        st.error(str(fout))
        return None

    s = samenvatting(regels)
    st.info(
        f"{s['regels']} regels ({_datum(s['van'])} t/m {_datum(s['tot'])}), "
        f"{s['geproduceerd']} geproduceerd, {s['afkeur']} afkeur. "
        f"Alle datums worden in {jaar} gezet. "
        f"Zonder datum: {s['zonder_datum']}. "
        f"Zonder (bekende) machine, alleen de machinegroep: {s['zonder_machine']}. "
        f"Verbeterd: {s['met_correctie']} regels."
    )
    gecorrigeerd = [r for r in regels if r["correcties"]]
    if gecorrigeerd:
        with st.expander(f"Wat er verbeterd wordt ({len(gecorrigeerd)} regels)"):
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Regel in Excel": r["bron_regel"],
                            "Artikelnummer": r["artikelnummer"],
                            "Verbetering": r["correcties"],
                        }
                        for r in gecorrigeerd
                    ]
                ),
                hide_index=True,
            )
    return lijst, regels


def afkeurlijsten_importeren():
    supabase = st.session_state.supabase
    st.subheader("Afkeurlijsten importeren")
    st.markdown(
        "**Te laden bestanden: de afkeurlijsten in Excel** "
        "(Sprints/CTX, EMAG, Hecs, Vertanding)"
    )
    try:
        per_lijst = aantal_per_lijst(supabase)
        st.caption(
            "Nu in de app: "
            + ", ".join(f"{lijst} {aantal}" for lijst, aantal in per_lijst.items())
            + " regels"
        )
    except Exception:
        st.caption("Nu in de app: onbekend (tabel afkeur_historie niet gevonden)")

    bestanden = st.file_uploader(
        "Kies een of meer afkeurlijsten (.xlsx)",
        type=["xlsx"],
        accept_multiple_files=True,
        key=f"upload_afkeurlijsten_{st.session_state.get('import_teller', 0)}",
    )
    if not bestanden:
        return

    klaar = {}  # lijst -> (bestandsnaam, regels)
    problemen = False
    for nummer, bestand in enumerate(bestanden):
        with st.container(border=True):
            uitkomst = _een_bestand(bestand, nummer)
        if uitkomst is None:
            problemen = True
            continue
        lijst, regels = uitkomst
        if lijst in klaar:
            st.error(f"Er zijn twee bestanden voor de lijst {lijst}. Kies er één.")
            problemen = True
        klaar[lijst] = (bestand.name, regels)

    if problemen:
        st.warning("Los eerst de meldingen hierboven op; daarna kun je importeren.")
        return

    st.caption(
        "Bij importeren worden per lijst de regels die nu in de app staan vervangen "
        f"({', '.join(klaar)}). De andere lijsten blijven staan."
    )
    if st.button("Importeren", type="primary", key="knop_afkeurlijsten"):
        bewaard = []
        for lijst, (naam, regels) in klaar.items():
            try:
                aantal = bewaar_afkeur_historie(supabase, lijst, regels)
            except Exception as fout:
                st.error(f"Opslaan van {lijst} ({naam}) mislukt: {fout}")
                return
            bewaard.append(f"{lijst} {aantal} regels")
        st.session_state.import_teller = st.session_state.get("import_teller", 0) + 1
        st.session_state.melding_beheer = "Afkeurlijsten bewaard: " + ", ".join(bewaard) + "."
        st.rerun()
