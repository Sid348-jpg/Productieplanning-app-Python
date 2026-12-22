# Gebruikers en de pagina's die de beheerder aan hen toewijst.
# - Tabel "gebruikers_toegang" (sql/2026-12-gebruikers-toegang.sql): per e-mailadres de lijst pagina's.
# - Een account aanmaken kan alleen met SUPABASE_SERVICE_KEY (secrets); die wordt alleen
#   hier gebruikt, door de beheerder, en nooit voor gewone gegevens.
import datetime as dt

import streamlit as st
from supabase import create_client

from utils.menu import toewijsbare_paginas

TABEL = "gebruikers_toegang"
# Pagina's die zijn vervangen: wie de oude had, krijgt de nieuwe (het oude Dashboard is nu de plattegrond)
OUDE_PAGINAS = {"paginas/startscherm.py": "paginas/stellingen.py"}
MIN_WACHTWOORD = 8


def schoon_email(email):
    return str(email or "").strip().lower()


def schone_paginas(paginas):
    """Alleen pagina's die bestaan en toe te wijzen zijn, in vaste volgorde."""
    gekozen = {OUDE_PAGINAS.get(b, b) for b in (paginas or [])}
    return [b for b in toewijsbare_paginas() if b in gekozen]


@st.cache_data(ttl=60, show_spinner=False)
def _laad_eigen(email):
    supabase = st.session_state.supabase
    try:
        antwoord = supabase.table(TABEL).select("paginas, mag_stoppen, mag_plaatsen").eq("email", email).execute()
    except Exception:  # kolom mag_plaatsen bestaat nog niet (SQL nog niet uitgevoerd)
        antwoord = supabase.table(TABEL).select("paginas, mag_stoppen").eq("email", email).execute()
    return antwoord.data[0] if antwoord.data else {"paginas": [], "mag_stoppen": False, "mag_plaatsen": False}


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


def eigen_mag_plaatsen(email):
    """Mag de ingelogde gebruiker bakken, pallets en materiaal plaatsen? Niet in de lijst of niet te lezen = nee."""
    try:
        return bool(_laad_eigen(schoon_email(email)).get("mag_plaatsen"))
    except Exception:
        return False


@st.cache_data(ttl=60, show_spinner=False)
def _laad_mag_gereedschap(email):
    antwoord = st.session_state.supabase.table(TABEL).select("mag_gereedschap").eq("email", email).execute()
    return bool(antwoord.data and antwoord.data[0].get("mag_gereedschap"))


def eigen_mag_gereedschap(email):
    """Mag de ingelogde gebruiker houders toevoegen en wijzigen? Niet in de lijst of niet te lezen = nee."""
    try:
        return _laad_mag_gereedschap(schoon_email(email))
    except Exception:
        return False


def laad_alle():
    """Alle gebruikers met hun pagina's (voor de beheerder). Geeft (rijen, foutmelding)."""
    try:
        supabase = st.session_state.supabase
        rijen = supabase.table(TABEL).select("*").order("email").execute()
        rijen = rijen.data or []
        return rijen, None
    except Exception as fout:
        return [], str(fout)


def bewaar_paginas(email, paginas, mag_stoppen=False, mag_plaatsen=None, mag_gereedschap=None):
    """Zet de pagina's en de rechten (orders stoppen, materiaal plaatsen) van een gebruiker (nieuw of bestaand).
    mag_plaatsen of mag_gereedschap=None: dat recht niet meesturen (blijft zoals het was)."""
    supabase = st.session_state.supabase
    rij = {
        "email": schoon_email(email),
        "paginas": schone_paginas(paginas),
        "mag_stoppen": bool(mag_stoppen),
        "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if mag_plaatsen is not None:
        rij["mag_plaatsen"] = bool(mag_plaatsen)
    if mag_gereedschap is not None:
        rij["mag_gereedschap"] = bool(mag_gereedschap)
    supabase.table(TABEL).upsert(
        rij,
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
