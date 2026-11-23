import datetime as dt

import streamlit as st


class _GeenGegevens(Exception):
    """Wordt gebruikt zodat een leeg antwoord NIET in de cache komt."""


@st.cache_data(ttl=300, show_spinner=False)
def _laad_uit_supabase(naam):
    supabase = st.session_state.supabase
    antwoord = (
        supabase.table("gegevens")
        .select("data, bijgewerkt")
        .eq("naam", naam)
        .execute()
    )
    if not antwoord.data:
        # Fout opgooien: Streamlit onthoudt dan niets en probeert het de volgende keer opnieuw
        raise _GeenGegevens()
    return antwoord.data[0]["data"], antwoord.data[0]["bijgewerkt"]


def laad_gegevens(naam):
    """Gegevens ophalen; 5 minuten onthouden zodat de app niet bij elke klik Supabase vraagt."""
    try:
        return _laad_uit_supabase(naam)
    except _GeenGegevens:
        return None, None


def wis_cache():
    """Alle onthouden gegevens vergeten (na import of na Order starten/stoppen)."""
    _laad_uit_supabase.clear()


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
    # Na opslaan de cache wissen, zodat iedereen meteen de nieuwe gegevens ziet
    wis_cache()