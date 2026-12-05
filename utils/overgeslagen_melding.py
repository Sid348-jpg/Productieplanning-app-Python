# Automatische pushmelding (ntfy, zie utils/ntfy.py) aan de leidinggevenden over nieuwe
# overgeslagen stappen.
# Wordt verstuurd door auto_import.py (draait automatisch op de pc), niet door de app zelf:
# de app draait alleen als iemand hem open heeft.
#
# Instelling in .streamlit/secrets.toml op de pc (nooit in de code):
#   NTFY_KANAAL_OVERGESLAGEN = "..."   (lange, onraadbare kanaalnaam)
import datetime as dt

from utils.overgeslagen import sleutel

# Bij de eerste keer alleen de stappen van de laatste zoveel dagen melden;
# oudere worden stil als 'gemeld' bewaard.
EERSTE_KEER_DAGEN = 7


def nieuwe_bevindingen(bevindingen, gemeld, nu, eerste_keer):
    """
    Welke bevindingen nog niet gemeld zijn. Geeft (te melden, nieuwe set 'gemeld').
    Bij de eerste keer worden alleen de laatste EERSTE_KEER_DAGEN dagen gemeld.
    """
    gemeld = set(gemeld)
    grens = nu - dt.timedelta(days=EERSTE_KEER_DAGEN)
    te_melden = []
    for b in bevindingen:
        k = sleutel(b)
        if k in gemeld:
            continue
        gemeld.add(k)
        if eerste_keer and b["sinds"] < grens:
            continue
        te_melden.append(b)
    return te_melden, gemeld


def melding_tekst(bevindingen, max_regels=15):
    """Titel en tekst van de pushmelding (ntfy): één regel per stap, de oudste eerst."""
    aantal = len(bevindingen)
    titel = f"{aantal} overgeslagen stap" + ("pen" if aantal != 1 else "")
    regels = [
        f"Order {b['nr']}: {b['plaats']}" + (f" ({b['operator']})" if b.get("operator") else "")
        for b in bevindingen[:max_regels]
    ]
    if aantal > max_regels:
        regels.append(f"en nog {aantal - max_regels}")
    regels += ["", "Zie de app: PCE > Overgeslagen stappen."]
    return titel, "\n".join(regels)
