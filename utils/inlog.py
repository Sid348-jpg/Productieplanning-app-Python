"""Inlog bijhouden: de Supabase-sessie op tijd verversen en het inlog-cookie gelijk houden.

Supabase geeft bij elke verversing een nieuw verversingstoken; het oude werkt daarna niet
meer (en hergebruik ervan kan de hele inlog intrekken). Daarom verversen we alleen tijdens
een paginarun (niet stil op de achtergrond) en zetten we het nieuwe token meteen in het
cookie. Zo klopt het cookie altijd en blijft de gebruiker ingelogd na het wisselen van
pagina of het terugkomen op telefoon/tablet.
"""

import time

# Zoveel seconden voor het verlopen verversen we al, zodat ook klikken binnen een
# fragment (zonder volledige paginarun) nog een geldig toegangstoken hebben.
MARGE_SECONDEN = 15 * 60


def moet_verversen(verloopt_op, nu, marge=MARGE_SECONDEN):
    """True als het toegangstoken (bijna) verlopen is of de verlooptijd onbekend is."""
    if not verloopt_op:
        return True
    return verloopt_op - nu < marge


def inlog_bijhouden(supabase, state):
    """Ververs de sessie als dat nodig is en geef een nieuw token door aan het cookie.

    state is st.session_state (of een dict in de tests). Zet state["nieuw_token"] als
    het cookie bijgewerkt moet worden. Fouten laten de gebruiker gewoon ingelogd.
    """
    try:
        sessie = supabase.auth.get_session()
        if sessie is None:
            return
        if moet_verversen(getattr(sessie, "expires_at", None), time.time()):
            sessie = supabase.auth.refresh_session().session or sessie
        token = sessie.refresh_token
    except Exception:
        return
    if state.get("onthouden") and token and token != state.get("cookie_token"):
        state["nieuw_token"] = token
