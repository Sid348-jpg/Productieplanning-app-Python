import datetime as dt

import streamlit as st

DATUM_FORMATEN = ["%d-%m-%Y", "%d-%m-%y", "%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d.%m.%Y"]


def lees_datum(tekst):
    """Tekst zoals 25-12-2026 omzetten naar een datum. Lukt het niet: None."""
    tekst = str(tekst).strip()
    for formaat in DATUM_FORMATEN:
        try:
            return dt.datetime.strptime(tekst, formaat).date()
        except ValueError:
            pass
    return None


def laad_vrije_dagen_rijen():
    """Alle vrije dagen uit Supabase, als lijst met datum en omschrijving."""
    supabase = st.session_state.supabase
    return (
        supabase.table("vrije_dagen")
        .select("datum, omschrijving")
        .order("datum")
        .execute()
        .data
        or []
    )


def laad_vrije_dagen():
    """Alle vrije dagen als verzameling datums (voor de rekenfuncties)."""
    try:
        return {dt.date.fromisoformat(r["datum"]) for r in laad_vrije_dagen_rijen()}
    except Exception:
        return set()