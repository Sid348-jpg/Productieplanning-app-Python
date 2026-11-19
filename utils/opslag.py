import streamlit as st


def laad_gegevens(naam):
    supabase = st.session_state.supabase
    antwoord = (
        supabase.table("gegevens")
        .select("data, bijgewerkt")
        .eq("naam", naam)
        .execute()
    )
    if antwoord.data:
        return antwoord.data[0]["data"], antwoord.data[0]["bijgewerkt"]
    return None, None