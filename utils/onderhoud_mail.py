"""
Mail bij het wekelijks onderhoud (oranje 1 keer, rood dagelijks).

Verzonden via de eigen bedrijfsmailbox (SMTP). Instellingen in de secrets
(.streamlit/secrets.toml en de secrets van Streamlit Cloud):
    SMTP_SERVER = "smtp.office365.com"
    SMTP_POORT = 587
    SMTP_GEBRUIKER = "onderhoud@..."
    SMTP_WACHTWOORD = "..."           # app-wachtwoord, nooit in git
    ONDERHOUD_MAIL_ONTVANGERS = ["naam@...", ...]
    APP_URL = "https://..."           # optioneel, link in de mail

Naast de mail gaat er een kort sms'je via CM.com als dat is ingesteld (zie utils/sms.py):
    CM_PRODUCTTOKEN = "..."
    SMS_ONTVANGERS_ONDERHOUD = ["06...", ...]
En een pushmelding via ntfy als dat is ingesteld (zie utils/ntfy.py):
    NTFY_KANAAL_ONDERHOUD = "..."
Het is genoeg als één van de drie (mail, sms of pushmelding) is ingesteld.

Gebruikt door de pagina Wekelijks onderhoud en door onderhoud_herinnering.py
(dagelijks via Taakplanner).
"""
import smtplib
from email.message import EmailMessage

from utils.ntfy import ntfy_instellingen, verstuur_melding
from utils.onderhoud import (
    laatste_controle,
    mail_tekst,
    melding_tekst,
    oranje_mail_nodig,
    rood_herinnering_nodig,
    sms_tekst,
)
from utils.sms import sms_instellingen, verstuur_sms

SMS_ONTVANGERS = "SMS_ONTVANGERS_ONDERHOUD"
NTFY_KANAAL = "NTFY_KANAAL_ONDERHOUD"


def mail_ingesteld(instellingen):
    return all(instellingen.get(k) for k in ("SMTP_SERVER", "SMTP_GEBRUIKER", "SMTP_WACHTWOORD")) and bool(
        instellingen.get("ONDERHOUD_MAIL_ONTVANGERS")
    )


def sms_ingesteld(instellingen):
    return sms_instellingen(instellingen, SMS_ONTVANGERS) is not None


def melding_ingesteld(instellingen):
    """Mail, sms of pushmelding (of meer) ingesteld."""
    return bool(_kanalen(instellingen))


def _kanalen(instellingen):
    """De ingestelde manieren van versturen: lijst (naam, functie die de controle verstuurt)."""
    kanalen = []
    if mail_ingesteld(instellingen):
        def mail(controle):
            onderwerp, tekst = mail_tekst(controle, instellingen.get("APP_URL", ""))
            verstuur(instellingen, onderwerp, tekst)
        kanalen.append(("mail", mail))
    sms = sms_instellingen(instellingen, SMS_ONTVANGERS)
    if sms:
        kanalen.append(("sms", lambda controle: verstuur_sms(sms, sms_tekst(controle))))
    push = ntfy_instellingen(instellingen, NTFY_KANAAL)
    if push:
        kanalen.append(("pushmelding", lambda controle: verstuur_melding(push, *melding_tekst(controle))))
    return kanalen


def verstuur(instellingen, onderwerp, tekst):
    """Eén mail naar alle ontvangers. Geeft een fout door als het niet lukt."""
    bericht = EmailMessage()
    bericht["Subject"] = onderwerp
    bericht["From"] = instellingen["SMTP_GEBRUIKER"]
    bericht["To"] = ", ".join(instellingen["ONDERHOUD_MAIL_ONTVANGERS"])
    bericht.set_content(tekst)
    with smtplib.SMTP(instellingen["SMTP_SERVER"], int(instellingen.get("SMTP_POORT", 587)), timeout=20) as server:
        server.starttls()
        server.login(instellingen["SMTP_GEBRUIKER"], instellingen["SMTP_WACHTWOORD"])
        server.send_message(bericht)


def _claim(supabase, controle, vandaag):
    """Datum van de laatste mail alvast zetten. Alleen als dat lukt (niemand anders
    was ons voor), wordt de mail verstuurd: zo komt er nooit dubbel een mail."""
    antwoord = (
        supabase.table("onderhoud_controles")
        .update({"laatste_mail_op": vandaag.isoformat()})
        .eq("id", controle["id"])
        .or_(f"laatste_mail_op.is.null,laatste_mail_op.lt.{vandaag.isoformat()}")
        .execute()
    )
    return bool(antwoord.data)


def _terugzetten(supabase, controle):
    supabase.table("onderhoud_controles").update(
        {"laatste_mail_op": controle.get("laatste_mail_op")}
    ).eq("id", controle["id"]).execute()


def melding_bij_controle(supabase, instellingen, controle, storingen_per_id, vandaag):
    """Mail, sms en/of pushmelding sturen als deze controle daar om vraagt.
    Geeft (verstuurd, fouten): verstuurd is een lijst met "mail", "sms" en/of "pushmelding".
    Lukte niets, dan wordt de datum teruggezet (volgende keer opnieuw) en komt er een fout.
    Lukte er één, dan blijft de datum staan (anders komen de andere berichten dubbel)."""
    kanalen = _kanalen(instellingen)
    if not kanalen:
        return [], []
    if not (oranje_mail_nodig(controle) or rood_herinnering_nodig(controle, storingen_per_id, vandaag)):
        return [], []
    if not _claim(supabase, controle, vandaag):
        return [], []
    verstuurd, fouten = [], []
    for naam, versturen in kanalen:
        try:
            versturen(controle)
            verstuurd.append(naam)
        except Exception as fout:
            fouten.append(f"{naam}: {fout}")
    if not verstuurd:
        _terugzetten(supabase, controle)  # morgen (of bij de volgende keer) opnieuw proberen
        raise RuntimeError("; ".join(fouten))
    return verstuurd, fouten


def dagelijkse_herinneringen(supabase, instellingen, vandaag):
    """Alle rode controles langs die nog geen monteur hebben: vandaag een mail, sms en/of
    pushmelding.
    Geeft (aantal machines gemeld, foutmeldingen)."""
    if not melding_ingesteld(instellingen):
        return 0, []
    alle = supabase.table("onderhoud_controles").select("*").execute().data or []
    # Alleen de laatste controle per machine telt (een nieuwere controle vervangt de oude)
    laatste = [laatste_controle(alle, m) for m in {c.get("machine") for c in alle}]
    rood = [c for c in laatste if c and c.get("status") == "rood" and not c.get("monteur_ingezet_op")]
    ids = [str(c["storing_id"]) for c in rood if c.get("storing_id")]
    storingen = {}
    if ids:
        for s in supabase.table("storingen").select("id, status").in_("id", ids).execute().data or []:
            storingen[str(s["id"])] = s
    verstuurd, fouten = 0, []
    for controle in rood:
        try:
            gelukt, deelfouten = melding_bij_controle(supabase, instellingen, controle, storingen, vandaag)
            if gelukt:
                verstuurd += 1
            fouten += [f"{controle.get('machine')}: {f}" for f in deelfouten]
        except Exception as fout:
            fouten.append(f"{controle.get('machine')}: {fout}")
    return verstuurd, fouten
