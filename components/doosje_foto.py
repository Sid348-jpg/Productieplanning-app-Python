import hashlib

import streamlit as st

from utils.doosje_lezen import lees_doosje


def doosje_foto(sleutel, soorten):
    """
    Foto van het doosje maken (telefoon/tablet) en de gegevens laten lezen.
    Geeft de gelezen gegevens (dict) alleen in de run direct na het lezen, anders None;
    de aanroeper zet ze dan in het formulier, vóór de velden worden getekend.
    """
    try:
        api_key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # geen secrets-bestand (bijv. in de tests)
        api_key = None
    with st.expander("📷 Foto van het doosje: gegevens overnemen", expanded=False):
        if not api_key:
            st.caption("Foto lezen staat nog niet aan (ANTHROPIC_API_KEY ontbreekt in de secrets).")
            return None
        foto = st.camera_input("Maak een foto van het doosje", key=f"{sleutel}_camera")
        if foto is None:
            return None
        if not st.button("Gegevens uit foto lezen", type="primary", width="stretch",
                         key=f"{sleutel}_lees"):
            return None
        try:
            with st.spinner("Foto wordt gelezen..."):
                gegevens = lees_doosje(foto.getvalue(), foto.type, api_key, soorten)
        except Exception as fout:
            st.error(f"De foto kon niet gelezen worden: {fout}")
            return None
        if not (gegevens["code"] or gegevens["omschrijving"]):
            st.warning("Er is geen tekst herkend. Maak de foto dichterbij en met genoeg licht.")
            return None
        st.success("Gelezen. Controleer de ingevulde gegevens hieronder.")
        gegevens["foto"] = hashlib.md5(foto.getvalue()).hexdigest()
        return gegevens
