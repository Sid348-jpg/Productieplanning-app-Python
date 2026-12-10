import streamlit as st

from utils.menu import pagina_kop
from utils.stelling_formulier import (
    MAX_NIVEAUS, MAX_PLEKKEN, MAX_REGELS, MAX_SECTIES, pdf_stelling,
)

pagina_kop("paginas/stelling.py")

st.write(
    "Druk een leeg formulier af in de vorm van de stelling en vul per plek met de hand in "
    "wat er ligt (artikelcode en aantal). Eén vel per sectie."
)

with st.form("stelling_form", border=True):
    k1, k2, k3 = st.columns(3)
    stelling = k1.text_input("Stelling", placeholder="bijv. A01", max_chars=10,
                             help="Leeg laten = met de hand invullen op het formulier.")
    van = k2.number_input("Sectie van", min_value=0, max_value=999, value=None, step=1,
                          placeholder="leeg = met de hand")
    tot = k3.number_input("Sectie tot en met", min_value=0, max_value=999, value=None, step=1,
                          placeholder="leeg = alleen 'van'",
                          help=f"Maximaal {MAX_SECTIES} vellen tegelijk.")
    k4, k5, k6 = st.columns(3)
    niveaus = k4.number_input("Niveaus (A = vloer)", 1, MAX_NIVEAUS, 5, 1)
    plekken = k5.number_input("Plekken per niveau", 1, MAX_PLEKKEN, 3, 1)
    regels = k6.number_input("Regels per plek", 1, MAX_REGELS, 4, 1)
    met_datum = st.checkbox("Datum van vandaag invullen")
    maken = st.form_submit_button("Formulier maken", type="primary")

if maken:
    st.session_state.stelling_pdf = pdf_stelling(
        stelling, van, tot, niveaus, plekken, regels, met_datum,
    )
    st.session_state.stelling_naam = stelling.strip().upper() or "leeg"

if st.session_state.get("stelling_pdf"):
    st.download_button(
        "Formulier downloaden (PDF)", icon=":material/picture_as_pdf:",
        data=st.session_state.stelling_pdf,
        file_name=f"stelling_{st.session_state.stelling_naam}.pdf",
        mime="application/pdf", on_click="ignore", key="stelling_download",
    )
