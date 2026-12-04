import datetime as dt

import streamlit as st


# Hoe lang opgehaalde gegevens en zware berekeningen onthouden worden (in seconden).
# Wijzigingen in de app zelf zijn direct zichtbaar (zie data_versie hieronder);
# gegevens die van buiten de app komen (bijv. de automatische import) na hooguit 15 minuten.
ONTHOUDEN = 900


@st.cache_resource
def _versie_teller():
    """Eén teller voor de hele app (voor alle gebruikers samen)."""
    return {"versie": 0}


def data_versie():
    """
    Het nummer van de huidige gegevens. Geef dit mee aan een onthouden berekening:
    na een wijziging in de app is het nummer hoger, dus wordt alles opnieuw berekend.
    """
    return _versie_teller()["versie"]


def nieuwe_versie():
    """Na opslaan in de app: onthouden berekeningen gelden niet meer."""
    _versie_teller()["versie"] += 1


class _GeenGegevens(Exception):
    """Wordt gebruikt zodat een leeg antwoord NIET in de cache komt."""


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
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
    """Gegevens ophalen; 15 minuten onthouden zodat de app niet bij elke klik Supabase vraagt."""
    try:
        return _laad_uit_supabase(naam)
    except _GeenGegevens:
        return None, None


def wis_cache():
    """Alle onthouden gegevens vergeten (na import of na Order starten/stoppen)."""
    _laad_uit_supabase.clear()
    nieuwe_versie()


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