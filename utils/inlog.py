"""Inlog bijhouden: de Supabase-sessie op tijd verversen en het inlog-cookie gelijk houden.

Supabase geeft bij elke verversing een nieuw verversingstoken; het oude werkt daarna niet
meer (en hergebruik ervan kan de hele inlog intrekken). Daarom verversen we alleen tijdens
een paginarun (niet stil op de achtergrond) en zetten we het nieuwe token meteen in het
cookie. Zo klopt het cookie altijd en blijft de gebruiker ingelogd na het wisselen van
pagina of het terugkomen op telefoon/tablet.

Meerdere tabbladen (of een telefoon die na het wisselen van app een nieuwe sessie krijgt)
delen hetzelfde token. De TokenKetting onthoudt op de server welk token al gebruikt is en
welke sessie eruit kwam, zodat een tweede tabblad die sessie overneemt in plaats van het
al gebruikte token nog eens naar Supabase te sturen (dat logde iedereen uit).
"""

import threading
import time

# Zoveel seconden voor het verlopen verversen we al, zodat ook klikken binnen een
# fragment (zonder volledige paginarun) nog een geldig toegangstoken hebben.
MARGE_SECONDEN = 15 * 60

# Hoe lang de server onthoudt welk token al gebruikt is, en hoeveel tokens maximaal.
BEWAAR_SECONDEN = 12 * 60 * 60
MAX_OPVOLGERS = 1000


def moet_verversen(verloopt_op, nu, marge=MARGE_SECONDEN):
    """True als het toegangstoken (bijna) verlopen is of de verlooptijd onbekend is."""
    if not verloopt_op:
        return True
    return verloopt_op - nu < marge


class TokenKetting:
    """Per al gebruikt verversingstoken: de sessie die eruit kwam (gedeeld door alle sessies)."""

    def __init__(self):
        self.slot = threading.Lock()
        self._opvolger = {}  # oud token -> (nieuwe sessie, moment)

    def onthoud(self, oud_token, sessie, nu):
        if not oud_token or sessie is None or sessie.refresh_token == oud_token:
            return
        self._opvolger.pop(oud_token, None)
        self._opvolger[oud_token] = (sessie, nu)
        grens = nu - BEWAAR_SECONDEN
        for token in [t for t, (_, wanneer) in self._opvolger.items() if wanneer < grens]:
            del self._opvolger[token]
        while len(self._opvolger) > MAX_OPVOLGERS:
            del self._opvolger[next(iter(self._opvolger))]

    def nieuwste(self, token, nu):
        """De nieuwste sessie die uit dit token voortkwam, of None als het nog niet gebruikt is."""
        sessie = None
        gezien = set()
        while token in self._opvolger and token not in gezien:
            gezien.add(token)
            volgende, wanneer = self._opvolger[token]
            if nu - wanneer > BEWAAR_SECONDEN:
                break
            sessie = volgende
            token = volgende.refresh_token
        return sessie


def geldige_sessie(supabase, token, ketting, nu=None):
    """Geef een geldige sessie bij dit verversingstoken en zet die in de Supabase-client.

    Heeft een andere sessie (ander tabblad) het token al gebruikt, dan nemen we diens
    nieuwste sessie over; alleen als die (bijna) verlopen is, verversen we zelf.
    Fouten (bv. token ongeldig) gaan naar de aanroeper.
    """
    nu = time.time() if nu is None else nu
    with ketting.slot:
        nieuwste = ketting.nieuwste(token, nu)
        if nieuwste is not None and not moet_verversen(nieuwste.expires_at, nu):
            supabase.auth.set_session(nieuwste.access_token, nieuwste.refresh_token)
            return nieuwste
        te_gebruiken = nieuwste.refresh_token if nieuwste is not None else token
        sessie = supabase.auth.refresh_session(te_gebruiken).session
        ketting.onthoud(te_gebruiken, sessie, nu)
        return sessie


def inlog_bijhouden(supabase, state, ketting):
    """Ververs de sessie als dat nodig is en geef een nieuw token door aan het cookie.

    state is st.session_state (of een dict in de tests). Zet state["nieuw_token"] als
    het cookie bijgewerkt moet worden. Fouten laten de gebruiker gewoon ingelogd.
    """
    try:
        # Sessie lezen zonder dat de client zelf (buiten de ketting om) ververst
        lees = getattr(supabase.auth, "_load_session", None) or supabase.auth.get_session
        sessie = lees()
        if sessie is None:
            return
        if moet_verversen(getattr(sessie, "expires_at", None), time.time()):
            sessie = geldige_sessie(supabase, sessie.refresh_token, ketting) or sessie
        token = sessie.refresh_token
    except Exception:
        return
    if state.get("onthouden") and token and token != state.get("cookie_token"):
        state["nieuw_token"] = token
