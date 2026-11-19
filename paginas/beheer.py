import pandas as pd
import streamlit as st

from utils.opslag import laad_gegevens

st.title("Beheer (importeren)")
st.subheader("Tijdelijk: gegevens bekijken")

supabase = st.session_state.supabase

st.write("**Weekbezetting** (eerste 5 regels)")
data, bijgewerkt = laad_gegevens("weekbezetting")
if data:
    st.dataframe(pd.DataFrame(data).head(5), hide_index=True)
else:
    st.write("Geen gegevens gevonden.")

for tabelnaam in ["order_starts", "afkeur_registraties"]:
    st.write(f"**{tabelnaam}** (5 regels)")
    try:
        antwoord = supabase.table(tabelnaam).select("*").limit(5).execute()
        if antwoord.data:
            st.dataframe(pd.DataFrame(antwoord.data), hide_index=True)
        else:
            st.write("Geen gegevens gevonden.")
    except Exception as fout:
        st.error(f"Fout bij {tabelnaam}: {fout}")