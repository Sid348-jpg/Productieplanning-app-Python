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


def eigen_mag_assemblage(email):
    """Mag de ingelogde gebruiker de assemblageplanning afvinken? Niet te lezen = nee."""
    return bool((laad_assemblage_rechten() or {}).get(schoon_email(email)))


def eigen_mag_volgen(email):
    """Mag de ingelogde gebruiker orders volgen? Niet te lezen = nee."""
    return bool((laad_volg_rechten() or {}).get(schoon_email(email)))


@st.cache_data(ttl=60, show_spinner=False)
def _laad_volg_rechten(email):
    rijen = st.session_state.supabase.table(TABEL).select("email, mag_volgen").execute()
    return {schoon_email(r["email"]): bool(r["mag_volgen"]) for r in rijen.data or []}


def laad_volg_rechten():
    """{email: mag orders volgen}; None als de kolom nog niet bestaat (SQL nog niet uitgevoerd)."""
    try:
        return _laad_volg_rechten(schoon_email(st.session_state.get("gebruiker")))
    except Exception:
        return None


@st.cache_data(ttl=60, show_spinner=False)
def _laad_assemblage_rechten(email):
    # email: alleen om per ingelogde gebruiker te onthouden (ieder leest wat hij mag zien)
    rijen = st.session_state.supabase.table(TABEL).select("email, mag_assemblage").execute()
    return {schoon_email(r["email"]): bool(r["mag_assemblage"]) for r in rijen.data or []}


def laad_assemblage_rechten():
    """{email: mag afvinken}; None als de kolom nog niet bestaat (SQL nog niet uitgevoerd)."""
    try:
        return _laad_assemblage_rechten(schoon_email(st.session_state.get("gebruiker")))
    except Exception:
        return None


def eigen_mag_klanten(email):
    """Mag de ingelogde gebruiker klanten uitnodigen? Niet te lezen = nee."""
    return bool((laad_klant_rechten() or {}).get(schoon_email(email)))


@st.cache_data(ttl=60, show_spinner=False)
def _laad_klant_rechten(email):
    rijen = st.session_state.supabase.table(TABEL).select("email, mag_klanten").execute()
    return {schoon_email(r["email"]): bool(r["mag_klanten"]) for r in rijen.data or []}


def laad_klant_rechten():
    """{email: mag klanten uitnodigen}; None als de kolom nog niet bestaat (SQL nog niet uitgevoerd)."""
    try:
        return _laad_klant_rechten(schoon_email(st.session_state.get("gebruiker")))
    except Exception:
        return None


HERSTEL_RECHTEN = ("mag_bakken_herplaatsen", "mag_status_herstellen")


@st.cache_data(ttl=60, show_spinner=False)
def _laad_herstel_rechten(email):
    rijen = st.session_state.supabase.table(TABEL).select("email, " + ", ".join(HERSTEL_RECHTEN)).execute()
    return {schoon_email(r["email"]): {k: bool(r[k]) for k in HERSTEL_RECHTEN} for r in rijen.data or []}


def laad_herstel_rechten():
    """{email: {mag_bakken_herplaatsen, mag_status_herstellen}}; None als de kolommen nog niet bestaan."""
    try:
        return _laad_herstel_rechten(schoon_email(st.session_state.get("gebruiker")))
    except Exception:
        return None


def eigen_mag_herstellen(email, recht):
    """Heeft de ingelogde gebruiker dit herstelrecht (zie HERSTEL_RECHTEN)? Niet te lezen = nee."""
    return bool((laad_herstel_rechten() or {}).get(schoon_email(email), {}).get(recht))


def laad_alle():
    """Alle gebruikers met hun pagina's (voor de beheerder). Geeft (rijen, foutmelding)."""
    try:
        supabase = st.session_state.supabase
        try:
            rijen = supabase.table(TABEL).select("email, paginas, mag_stoppen, mag_plaatsen").order("email").execute()
        except Exception:  # kolom mag_plaatsen bestaat nog niet (SQL nog niet uitgevoerd)
            rijen = supabase.table(TABEL).select("email, paginas, mag_stoppen").order("email").execute()
        rijen = rijen.data or []
        return rijen, None
    except Exception as fout:
        return [], str(fout)


def bewaar_paginas(email, paginas, mag_stoppen=False, mag_plaatsen=None, mag_assemblage=None,
                   mag_volgen=None, mag_klanten=None, herstel=None):
    """Zet de pagina's en de rechten (orders stoppen, materiaal plaatsen, assemblage afvinken, orders volgen, klanten uitnodigen) van een gebruiker (nieuw of bestaand).
    mag_plaatsen, mag_assemblage, mag_volgen of mag_klanten=None: dat recht niet meesturen (blijft zoals het was).
    herstel: {recht: ja/nee} voor HERSTEL_RECHTEN, of None = niet meesturen."""
    supabase = st.session_state.supabase
    rij = {
        "email": schoon_email(email),
        "paginas": schone_paginas(paginas),
        "mag_stoppen": bool(mag_stoppen),
        "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if mag_plaatsen is not None:
        rij["mag_plaatsen"] = bool(mag_plaatsen)
    if mag_assemblage is not None:
        rij["mag_assemblage"] = bool(mag_assemblage)
    if mag_volgen is not None:
        rij["mag_volgen"] = bool(mag_volgen)
    if mag_klanten is not None:
        rij["mag_klanten"] = bool(mag_klanten)
    rij.update({k: bool(v) for k, v in (herstel or {}).items() if k in HERSTEL_RECHTEN})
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
