# Automatisch mailtje (en sms'je en pushmelding, zie utils/sms.py en utils/ntfy.py) aan de
# leidinggevenden over overgeslagen stappen.
# Wordt verstuurd door auto_import.py (draait automatisch op de pc), niet door de app zelf:
# de app draait alleen als iemand hem open heeft.
#
# Instellingen in .streamlit/secrets.toml (nooit in de code). Het mailaccount is hetzelfde
# als voor de andere mails van de app:
#   SMTP_SERVER           = "smtp.office365.com"     (optioneel, dit is de standaard)
#   SMTP_POORT            = 587                      (optioneel, dit is de standaard)
#   SMTP_GEBRUIKER        = "noreply@..."            (Office 365-account, ook de afzender)
#   SMTP_WACHTWOORD       = "..."
#   LEIDINGGEVENDE_EMAILS = ["naam@...", "naam2@..."]
import datetime as dt
import smtplib
from email.message import EmailMessage

from utils.overgeslagen import sleutel
from utils.sms import passend

# Bij de eerste keer alleen de stappen van de laatste zoveel dagen mailen;
# oudere worden stil als 'gemeld' bewaard.
EERSTE_KEER_DAGEN = 7


def mail_instellingen(geheim):
    """Instellingen uit de secrets, of None als er iets ontbreekt."""
    afzender = str(geheim.get("SMTP_GEBRUIKER") or "").strip()
    wachtwoord = geheim.get("SMTP_WACHTWOORD")
    ontvangers = geheim.get("LEIDINGGEVENDE_EMAILS") or []
    if isinstance(ontvangers, str):
        ontvangers = [ontvangers]
    ontvangers = [str(o).strip() for o in ontvangers if str(o).strip()]
    if not (afzender and wachtwoord and ontvangers):
        return None
    return {
        "afzender": afzender,
        "wachtwoord": wachtwoord,
        "ontvangers": ontvangers,
        "server": geheim.get("SMTP_SERVER") or "smtp.office365.com",
        "poort": int(geheim.get("SMTP_POORT") or 587),
    }


def nieuwe_bevindingen(bevindingen, gemeld, nu, eerste_keer):
    """
    Welke bevindingen nog niet gemaild zijn. Geeft (te mailen, nieuwe set 'gemeld').
    Bij de eerste keer worden alleen de laatste EERSTE_KEER_DAGEN dagen gemaild.
    """
    gemeld = set(gemeld)
    grens = nu - dt.timedelta(days=EERSTE_KEER_DAGEN)
    te_mailen = []
    for b in bevindingen:
        k = sleutel(b)
        if k in gemeld:
            continue
        gemeld.add(k)
        if eerste_keer and b["sinds"] < grens:
            continue
        te_mailen.append(b)
    return te_mailen, gemeld


def mail_tekst(bevindingen):
    """Onderwerp en tekst van het mailtje."""
    aantal = len(bevindingen)
    onderwerp = (
        f"Productieplanning: {aantal} overgeslagen stap"
        + ("pen" if aantal != 1 else "")
    )
    regels = [
        "Beste leidinggevende,",
        "",
        "De volgende stappen zijn niet in de app gestart en gestopt, terwijl de order wel "
        "verder is gegaan:",
        "",
    ]
    for b in bevindingen:
        regel = (
            f"- Order {b['nr']} (artikel {b['artikel']}): {b['plaats']} overgeslagen. "
            f"{b['toelichting']}."
        )
        if b.get("operator"):
            regel += f" Operator: {b['operator']}."
        regel += f" ({b['sinds']:%d-%m-%Y %H:%M})"
        regels.append(regel)
    regels += [
        "",
        "Het volledige overzicht staat in de app: Procesefficiëntie (PCE), "
        "tabblad Overgeslagen stappen.",
        "",
        "Dit is een automatisch bericht, je kunt er niet op antwoorden.",
    ]
    return onderwerp, "\n".join(regels)


def sms_tekst(bevindingen):
    """Kort sms'je (1 sms) naast de mail: aantal en de eerste order."""
    aantal = len(bevindingen)
    eerste = bevindingen[0]
    voor = f"Productieplanning: {aantal} overgeslagen stap" + ("pen" if aantal != 1 else "") + ". "
    midden = f"{'O.a. o' if aantal > 1 else 'O'}rder {eerste['nr']}: {eerste['plaats']}."
    na = " Zie mail of app: PCE > Overgeslagen stappen."
    return passend(voor, midden, na)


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


def verstuur(instellingen, onderwerp, tekst):
    bericht = EmailMessage()
    bericht["From"] = instellingen["afzender"]
    bericht["To"] = ", ".join(instellingen["ontvangers"])
    bericht["Subject"] = onderwerp
    bericht.set_content(tekst)
    with smtplib.SMTP(instellingen["server"], instellingen["poort"], timeout=30) as server:
        server.starttls()
        server.login(instellingen["afzender"], instellingen["wachtwoord"])
        server.send_message(bericht)
