# Wie mag de finance-app gebruiken (zonder Streamlit, zodat het te testen is).


def email_lijst(waarde):
    """Lijst of tekst met komma's -> verzameling e-mailadressen in kleine letters."""
    if not waarde:
        return set()
    if isinstance(waarde, str):
        waarde = waarde.split(",")
    return {str(e).strip().lower() for e in waarde if str(e).strip()}


def heeft_toegang(email, beheerder_email, extra_emails=None):
    """True voor de beheerder en voor de e-mailadressen in FINANCE_EMAILS."""
    email = str(email or "").strip().lower()
    if not email:
        return False
    return email in email_lijst([beheerder_email]) | email_lijst(extra_emails)


def kies_startpagina(indeling, voorkeur="paginas/stellingen.py"):
    """De pagina die opent na het inloggen: het Dashboard (plattegrond), anders de eerste in het menu."""
    bestanden = [b for lijst in indeling.values() for b in lijst]
    if voorkeur in bestanden or not bestanden:
        return voorkeur
    return bestanden[0]
