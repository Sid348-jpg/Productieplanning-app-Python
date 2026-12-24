# Knop "Vraag Claude" met venster: vragen stellen over de planning. Alleen voor de beheerder.
import datetime as dt

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import juiste_plaats
from utils.claude_vraag import VraagFout, planning_als_tekst, vraag_claude
from utils.status import status_per_bewerking
from utils.week_schuiven import schuif_uren


def huidige_planning(vandaag):
    """De planning zoals de Productieplanning die toont, als tekst; None als er geen planning is."""
    planning = status_per_bewerking()
    if planning.empty:
        return None
    jaar, week, _ = vandaag.isocalendar()
    huidige_week = f"{jaar}-{week:02d}"
    planning["plaats"] = planning["plaats"].map(juiste_plaats)
    planning["uren"] = pd.to_numeric(planning["uren"], errors="coerce").fillna(0)
    planning["start_volgend"] = pd.to_datetime(
        planning["startVolgend"], format="%d-%m-%Y", errors="coerce"
    )
    planning, _ = schuif_uren(planning, huidige_week)
    return planning_als_tekst(planning, huidige_week, vandaag)


@st.dialog("Vraag Claude over de planning", width="large")
def _venster():
    sleutel = st.secrets.get("ANTHROPIC_API_KEY", "")
    if not sleutel:
        st.info("Er is nog geen API-sleutel. Zet ANTHROPIC_API_KEY in de secrets van de app.")
        return
    with st.form("claude_vraag"):
        vraag = st.text_area("Je vraag", placeholder="Bijv. welke orders lopen achter op de Sprint 65?")
        verstuur = st.form_submit_button("Vraag", type="primary")
    if verstuur and vraag.strip():
        planning = huidige_planning(dt.date.today())
        if planning is None:
            st.warning("Er is nog geen weekbezetting geïmporteerd.")
            return
        try:
            with st.spinner("Claude denkt na..."):
                antwoord, kosten = vraag_claude(sleutel, vraag.strip(), planning)
        except VraagFout as fout:
            st.session_state.pop("claude_antwoord", None)
            st.error(str(fout))
        else:
            st.session_state.claude_antwoord = (vraag.strip(), antwoord, kosten)
    if st.session_state.get("claude_antwoord"):
        gesteld, antwoord, kosten = st.session_state.claude_antwoord
        st.markdown(f"**{gesteld}**")
        st.markdown(antwoord)
        st.caption(f"Kosten van deze vraag: ongeveer ${kosten:.2f}. Controleer belangrijke antwoorden in de planning.")


def claude_knop():
    """De knop op het Dashboard; anderen dan de beheerder zien niets."""
    if st.session_state.get("is_beheerder") and st.button(
        "Vraag Claude", icon=":material/forum:", key="vraag_claude"
    ):
        _venster()
