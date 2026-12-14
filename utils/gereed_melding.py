"""
Pushmelding (ntfy, zie utils/ntfy.py) als er een De Gier-bak op de parkeerplaats gereed product wordt gezet
(plekken GEREED-1.., onder de Emag op de plattegrond). De vaste controleurs controleren daar het aantal en
de waskwaliteit en zetten de bak daarna op de voorraad.

Instelling in de secrets (.streamlit/secrets.toml en de secrets van Streamlit Cloud, nooit in de code):
    NTFY_KANAAL_GEREED = "..."   # lange, onraadbare kanaalnaam; de controleurs abonneren zich hierop
Ontbreekt het kanaal, dan gaat er geen melding (geen fout).
"""
from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding

NTFY_KANAAL = "NTFY_KANAAL_GEREED"


def melding_tekst(code, artikel, po_nummer, aantal, door=""):
    """Titel en tekst van de pushmelding."""
    bakken = f"{int(aantal)} bak" + ("ken" if int(aantal) != 1 else "")
    titel = f"Gereed product te controleren: {bakken} op {code}"
    regels = [
        f"Order {po_nummer}" if po_nummer else "",
        f"Artikel {artikel}" if artikel else "",
        f"Neergezet door {door}" if door else "",
        "",
        "Controleer het aantal en de waskwaliteit en zet de bakken op de voorraad.",
        "Daarna in de app (Dashboard) de bak weghalen van de plek.",
    ]
    return titel, "\n".join(r for i, r in enumerate(regels) if r or i == 3)


def stuur_melding(geheim, code, artikel, po_nummer, aantal, door=""):
    """Stuurt de melding. True = verstuurd, False = geen kanaal ingesteld. Een fout van de server gaat door."""
    instellingen = ntfy_instellingen(geheim, NTFY_KANAAL)
    if instellingen is None:
        return False
    titel, tekst = melding_tekst(code, artikel, po_nummer, aantal, door)
    verstuur_melding(instellingen, titel, tekst, NORMAAL, ("package",))
    return True
