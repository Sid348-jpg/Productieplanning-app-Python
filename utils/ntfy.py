"""
Pushmelding op de telefoon via ntfy (https://ntfy.sh): overgeslagen stappen en wekelijks
onderhoud. Gratis, zonder account.

De ontvangers installeren de app ntfy (App Store / Play Store) en abonneren zich op de
kanaalnaam. Iedereen die de kanaalnaam kent kan meelezen: gebruik dus een lange,
onraadbare naam (bijv. degier-onderhoud-7f3k9q2x) en zet die alleen in de secrets.

Instellingen in .streamlit/secrets.toml en de secrets van Streamlit Cloud (nooit in de code):
    NTFY_KANAAL_ONDERHOUD    = "..."   # wekelijks onderhoud (app en onderhoud_herinnering.py)
    NTFY_KANAAL_OVERGESLAGEN = "..."   # overgeslagen stappen (auto_import.py op de pc)
    NTFY_SERVER              = "https://ntfy.sh"   # optioneel, eigen server
    NTFY_TOKEN               = "..."               # optioneel, alleen bij een beveiligde server
    APP_URL                  = "https://..."       # optioneel: tik op de melding opent de app
Ontbreekt het kanaal, dan gaat er geen melding.

Staat de omgevingsvariabele NTFY_UIT op 1, dan gaat er ook geen melding: zo sturen de
automatische tests en de snelheidstest nooit echte meldingen, ook niet als ze de echte
secrets inlezen.
"""
import json
import os
import re
import urllib.error
import urllib.request

STANDAARD_SERVER = "https://ntfy.sh"
MAX_TEKENS = 3500  # ntfy neemt tot 4096 bytes; ruim eronder blijven

# Prioriteit in ntfy: 3 = normaal, 4 = hoog, 5 = urgent (komt ook door bij stil)
NORMAAL, HOOG, URGENT = 3, 4, 5


def ntfy_instellingen(geheim, sleutel_kanaal):
    """Instellingen uit de secrets, of None als het kanaal ontbreekt (of NTFY_UIT=1)."""
    if os.environ.get("NTFY_UIT") == "1":
        return None
    kanaal = str(geheim.get(sleutel_kanaal) or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", kanaal):
        return None
    return {
        "server": str(geheim.get("NTFY_SERVER") or STANDAARD_SERVER).strip().rstrip("/"),
        "kanaal": kanaal,
        "token": str(geheim.get("NTFY_TOKEN") or "").strip(),
        "app_url": str(geheim.get("APP_URL") or "").strip(),
    }


def verstuur_melding(instellingen, titel, tekst, prioriteit=NORMAAL, labels=()):
    """Eén pushmelding naar het kanaal. Geeft een fout door als het niet lukt."""
    tekst = str(tekst or "")
    if len(tekst) > MAX_TEKENS:
        tekst = tekst[: MAX_TEKENS - 3].rstrip() + "..."
    bericht = {
        "topic": instellingen["kanaal"],
        "title": str(titel or "")[:250],
        "message": tekst,
        "priority": int(prioriteit),
        "tags": list(labels),
    }
    if instellingen.get("app_url"):
        bericht["click"] = instellingen["app_url"]
    koppen = {"Content-Type": "application/json"}
    if instellingen.get("token"):
        koppen["Authorization"] = f"Bearer {instellingen['token']}"
    verzoek = urllib.request.Request(
        instellingen["server"] + "/",
        data=json.dumps(bericht).encode("utf-8"),
        headers=koppen,
        method="POST",
    )
    try:
        with urllib.request.urlopen(verzoek, timeout=20) as antwoord:
            antwoord.read()
    except urllib.error.HTTPError as fout:
        inhoud = fout.read().decode("utf-8", "replace")
        try:
            uitleg = json.loads(inhoud).get("error") or inhoud
        except ValueError:
            uitleg = inhoud
        raise RuntimeError(f"pushmelding niet verstuurd ({fout.code}): {str(uitleg)[:200]}") from None
    except urllib.error.URLError as fout:
        raise RuntimeError(f"pushmelding niet verstuurd: {fout.reason}") from None
