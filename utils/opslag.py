import datetime as dt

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


def bewaar_gegevens(naam, data):
    """Een lijst (bijv. weekbezetting) in Supabase bewaren; de oude lijst wordt vervangen."""
    supabase = st.session_state.supabase
    supabase.table("gegevens").upsert(
        {
            "naam": naam,
            "data": data,
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        },
        on_conflict="naam",
    ).execute()