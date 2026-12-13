# Gebruikers en de pagina's die de beheerder aan hen toewijst.
# - Tabel "gebruikers_toegang" (sql/2026-12-gebruikers-toegang.sql): per e-mailadres de lijst pagina's.
# - Een account aanmaken kan alleen met SUPABASE_SERVICE_KEY (secrets); die wordt alleen
#   hier gebruikt, door de beheerder, en nooit voor gewone gegevens.
import datetime as dt

import streamlit as st
from supabase import create_client

from utils.menu import toewijsbare_paginas

TABEL = "gebruikers_toegang"
MIN_WACHTWOORD = 8


def schoon_email(email):
    return str(email or "").strip().lower()


def schone_paginas(paginas):
    """Alleen pagina's die bestaan en toe te wijzen zijn, in vaste volgorde."""
    gekozen = set(paginas or [])
    return [b for b in toewijsbare_paginas() if b in gekozen]


@st.cache_data(ttl=60, show_spinner=False)
def _laad_eigen(email):
    supabase = st.session_state.supabase
    # "*": werkt ook als een nieuwe kolom (zoals mag_gietwerk) nog niet bestaat
    antwoord = supabase.table(TABEL).select("*").eq("email", email).execute()
    return antwoord.data[0] if antwoord.data else {"paginas": [], "mag_stoppen": False, "mag_gietwerk": False}


def eigen_paginas(email):
    """
    Pagina's van de ingelogde gebruiker. Geeft (lijst, foutmelding).
    Niet in de lijst of de tabel niet te lezen = geen pagina's.
    """
    try:
        return schone_paginas(_laad_eigen(schoon_email(email))["paginas"]), None
    except Exception as fout:
        return [], str(fout)


def eigen_mag_stoppen(email):
    """Mag de ingelogde gebruiker orders stoppen? Niet in de lijst of niet te lezen = nee."""
    try:
        return bool(_laad_eigen(schoon_email(email)).get("mag_stoppen"))
    except Exception:
        return False


def eigen_mag_gietwerk(email):
    """Mag de ingelogde gebruiker pallets ruw gietwerk invullen? Niet in de lijst of niet te lezen = nee."""
    try:
        return bool(_laad_eigen(schoon_email(email)).get("mag_gietwerk"))
    except Exception:
        return False


def laad_alle():
    """Alle gebruikers met hun pagina's (voor de beheerder). Geeft (rijen, foutmelding)."""
    try:
        supabase = st.session_state.supabase
        rijen = supabase.table(TABEL).select("*").order("email").execute().data or []
        return rijen, None
    except Exception as fout:
        return [], str(fout)


def bewaar_paginas(email, paginas, mag_stoppen=False, mag_gietwerk=False):
    """Zet de pagina's, het recht om orders te stoppen en om ruw gietwerk in te vullen (nieuw of bestaand)."""
    supabase = st.session_state.supabase
    supabase.table(TABEL).upsert(
        {
            "email": schoon_email(email),
            "paginas": schone_paginas(paginas),
            "mag_stoppen": bool(mag_stoppen),
            "mag_gietwerk": bool(mag_gietwerk),
            "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
        },
        on_conflict="email",
    ).execute()
    st.cache_data.clear()


def trek_toegang_in(email):
    """Haalt de gebruiker uit de lijst (geen pagina's meer). Het account blijft bestaan."""
    supabase = st.session_state.supabase
    supabase.table(TABEL).delete().eq("email", schoon_email(email)).execute()
    st.cache_data.clear()


def maak_account(email, wachtwoord):
    """Maakt een inlog-account aan in Supabase Authentication. Gooit een fout als het niet lukt."""
    sleutel = st.secrets.get("SUPABASE_SERVICE_KEY")
    if not sleutel:
        raise RuntimeError("SUPABASE_SERVICE_KEY staat nog niet in de secrets.")
    beheer = create_client(st.secrets["SUPABASE_URL"], sleutel)
    beheer.auth.admin.create_user(
        {"email": schoon_email(email), "password": wachtwoord, "email_confirm": True}
    )
