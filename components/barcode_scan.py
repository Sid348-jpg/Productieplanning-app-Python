import hashlib

import streamlit as st

from utils.barcode import lees_barcodes, normaliseer


def barcode_scan(sleutel):
    """
    Barcode van een doosje: foto maken (telefoon/tablet) of het getal intikken/scannen met een
    losse scanner. Geeft het getal alleen de eerste keer dat het gelezen wordt, anders None.
    De laatst gelezen waarde blijft in st.session_state[sleutel + "_laatste"] (voor het opslaan).
    """
    laatste = f"{sleutel}_laatste"
    gevonden = None
    with st.expander("▥ Barcode scannen of getal intikken", expanded=False):
        foto = st.camera_input("Maak een foto van de barcode", key=f"{sleutel}_camera")
        if foto is not None:
            hash_ = hashlib.md5(foto.getvalue()).hexdigest()
            if st.session_state.get(f"{sleutel}_foto") != hash_:
                st.session_state[f"{sleutel}_foto"] = hash_
                try:
                    codes = lees_barcodes(foto.getvalue())
                except Exception as fout:
                    codes = []
                    st.error(f"De foto kon niet gelezen worden: {fout}")
                if codes:
                    gevonden = normaliseer(codes[0])
                else:
                    st.warning("Geen barcode herkend. Ga dichterbij, houd de camera stil en zorg "
                               "voor genoeg licht. Of tik het getal hieronder in.")
        getal = st.text_input("Of tik het getal van de barcode in (of scan het met een scanner)",
                              key=f"{sleutel}_getal")
        if getal and normaliseer(getal) != st.session_state.get(f"{sleutel}_getal_laatste"):
            st.session_state[f"{sleutel}_getal_laatste"] = normaliseer(getal)
            gevonden = normaliseer(getal)
    if gevonden:
        st.session_state[laatste] = gevonden
        return gevonden
    return None


def barcode_vergeten(sleutel):
    """Na het opslaan: dezelfde barcode mag weer gescand worden."""
    for naam in ("foto", "getal_laatste", "laatste", "getal", "camera"):
        st.session_state.pop(f"{sleutel}_{naam}", None)
