# Tabblad Parameters op de pagina Beheer (alleen beheerder):
# de extra parameters van Gereedschap testen per bewerking beheren.
import streamlit as st

from utils import gereedschap_opslag as op

BEWERKINGEN = ["Draaien", "Frezen", "Vertanden"]


def _klaar(melding):
    st.session_state.melding_parameters = melding
    st.rerun()


def _parameter(p, tests):
    aantal = op.aantal_tests_met_parameter(p, tests)
    eenheid = f" ({p['eenheid']})" if p.get("eenheid") else ""
    with st.expander(f"{p['naam']}{eenheid} · ingevuld in {aantal} test(s)"):
        kol1, kol2, kol3 = st.columns([3, 2, 1])
        naam = kol1.text_input("Naam", value=p["naam"], key=f"par_naam_{p['id']}")
        nieuwe_eenheid = kol2.text_input("Eenheid", value=p.get("eenheid") or "",
                                         key=f"par_eenheid_{p['id']}")
        volgorde = kol3.number_input("Volgorde", value=int(p.get("volgorde") or 0),
                                     step=1, key=f"par_volgorde_{p['id']}")
        if st.button("Opslaan", key=f"par_opslaan_{p['id']}"):
            try:
                op.wijzig_parameter(p, naam, nieuwe_eenheid, volgorde, tests)
            except ValueError as fout:
                st.warning(str(fout))
            else:
                _klaar(f"Parameter '{naam.strip()}' opgeslagen.")
        st.divider()
        if aantal:
            st.caption(f"Verwijderen haalt de parameter uit het formulier; de waarden "
                       f"in de {aantal} oude test(s) blijven bewaard.")
        zeker = st.checkbox(f"Ja, '{p['naam']}' verwijderen", key=f"par_weg_zeker_{p['id']}")
        if st.button("Verwijderen", key=f"par_weg_{p['id']}", disabled=not zeker):
            op.verwijder_parameter(p)
            _klaar(f"Parameter '{p['naam']}' verwijderd.")


def parameters_tab():
    """Inhoud van het tabblad Parameters."""
    if st.session_state.get("melding_parameters"):
        st.success(st.session_state.pop("melding_parameters"))
    st.caption("Extra velden in het formulier van Gereedschap testen, per bewerking. "
               "Lage volgorde staat bovenaan. Een nieuwe naam wordt ook in de "
               "opgeslagen tests aangepast. Nieuwe parameters voeg je toe in het "
               "formulier (+ Parameter toevoegen).")
    tests = op.laad_tests()
    bewerking = st.segmented_control("Bewerking", BEWERKINGEN, default="Draaien",
                                     key="par_bewerking")
    if not bewerking:
        return
    params = op.parameters_voor(bewerking)
    if not params:
        st.info(f"Nog geen extra parameters voor {bewerking}.")
    for p in params:
        _parameter(p, tests)
