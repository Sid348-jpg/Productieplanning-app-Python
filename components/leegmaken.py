"""Blok 'Leegmaken' onderaan een pagina: oude gegevens echt verwijderen (alleen de beheerder)."""

import datetime as dt

import streamlit as st

from utils.pce import AMS


def leegmaak_blok(sleutel, uitleg, kies, omschrijf, verwijder, na_afloop):
    """
    kies(tot): wat er weg mag t/m die datum; omschrijf(keuze): (aantal, tekst);
    verwijder(keuze): echt verwijderen, geeft een waarschuwing of None;
    na_afloop(): onthouden gegevens vergeten.
    """
    if not st.session_state.get("is_beheerder"):
        return
    for soort in ("melding", "waarschuwing"):
        tekst = st.session_state.pop(f"lm_{sleutel}_{soort}", None)
        if tekst:
            (st.success if soort == "melding" else st.warning)(tekst)

    # Schakelaar i.p.v. uitklapblok: dicht wordt er niets opgehaald
    if not st.toggle("🗑️ Lijst leegmaken (beheerder)", key=f"lm_{sleutel}_open"):
        return
    with st.container(border=True):
        st.caption(uitleg)
        vandaag = dt.datetime.now(AMS).date()
        tot = st.date_input(
            "Verwijderen tot en met", value=vandaag - dt.timedelta(days=30), max_value=vandaag,
            format="DD-MM-YYYY", key=f"lm_{sleutel}_tot",
        )
        if not tot:
            return
        try:
            keuze = kies(tot)
        except Exception as fout:
            st.error(f"Ophalen mislukt, er is niets verwijderd: {fout}")
            return
        aantal, tekst = omschrijf(keuze)
        st.write(tekst)
        if not aantal:
            return
        # Aantal en datum in de sleutel: verandert de keuze, dan moet het vinkje opnieuw
        zeker = st.checkbox(
            "Ja, definitief verwijderen. Dit kan niet ongedaan worden gemaakt.",
            key=f"lm_{sleutel}_zeker_{tot}_{aantal}",
        )
        if not st.button(
            "Definitief verwijderen", type="primary", disabled=not zeker, key=f"lm_{sleutel}_knop"
        ):
            return
        with st.spinner("Bezig met verwijderen..."):
            try:
                waarschuwing = verwijder(keuze)
            except Exception as fout:
                na_afloop()
                st.error(f"Verwijderen is niet (helemaal) gelukt: {fout}")
                return
        na_afloop()
        st.session_state[f"lm_{sleutel}_melding"] = f"Leeggemaakt t/m {tot.strftime('%d-%m-%Y')}."
        st.session_state[f"lm_{sleutel}_waarschuwing"] = waarschuwing
        st.rerun()
