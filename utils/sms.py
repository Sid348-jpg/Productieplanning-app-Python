"""
Sms'jes via CM.com, naast de mails van de app (overgeslagen stappen en wekelijks onderhoud).

Elk sms'je is precies 1 sms (max 160 tekens, alleen tekens uit de gewone sms-tekenset),
zodat het nooit in stukken gaat en dus niet meer kost dan nodig. De details staan in de
mail en in de app.

Instellingen in .streamlit/secrets.toml en de secrets van Streamlit Cloud (nooit in de code):
    CM_PRODUCTTOKEN             = "..."          # sleutel van het CM.com-account
    SMS_AFZENDER                = "DeGier"       # optioneel, max 11 letters/cijfers
    SMS_ONTVANGERS_OVERGESLAGEN = ["06...", ...] # leidinggevenden (auto_import.py op de pc)
    SMS_ONTVANGERS_ONDERHOUD    = ["06...", ...] # onderhoudsgroep (app en onderhoud_herinnering.py)
Ontbreekt de sleutel of de lijst, dan gaat er geen sms (de mail gaat gewoon door).
"""
import json
import re
import unicodedata
import urllib.error
import urllib.request

CM_ADRES = "https://gw.messaging.cm.com/v1.0/message"
MAX_TEKENS = 160
STANDAARD_AFZENDER = "DeGier"

# Gewone sms-tekenset (GSM 03.38, zonder de tekens die dubbel tellen). Valt een teken
# hierbuiten, dan wordt de hele sms veel korter (70 tekens), dus die tekens vervangen we.
GSM_TEKENS = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)


def sms_instellingen(geheim, sleutel_ontvangers):
    """Instellingen uit de secrets, of None als er iets ontbreekt."""
    token = str(geheim.get("CM_PRODUCTTOKEN") or "").strip()
    ontvangers = geheim.get(sleutel_ontvangers) or []
    if isinstance(ontvangers, str):
        ontvangers = [ontvangers]
    nummers = [n for n in (telefoonnummer(o) for o in ontvangers) if n]
    if not (token and nummers):
        return None
    afzender = re.sub(r"[^A-Za-z0-9 ]", "", str(geheim.get("SMS_AFZENDER") or STANDAARD_AFZENDER))
    return {
        "token": token,
        "afzender": afzender.strip()[:11] or STANDAARD_AFZENDER,
        "ontvangers": nummers,
    }


def telefoonnummer(tekst):
    """Nummer in de vorm die CM.com wil (0031612345678). Leeg als het geen nummer is.
    Een nummer zonder landcode (06...) wordt als Nederlands gezien."""
    nummer = re.sub(r"[\s\-().]", "", str(tekst or ""))
    if nummer.startswith("+"):
        nummer = "00" + nummer[1:]
    elif nummer.startswith("0") and not nummer.startswith("00"):
        nummer = "0031" + nummer[1:]
    if not re.fullmatch(r"00\d{8,15}", nummer):
        return ""
    return nummer


def sms_tekens(tekst):
    """Tekst met alleen tekens uit de gewone sms-tekenset (ë -> e, € -> EUR, enz.)."""
    uit = []
    for teken in str(tekst or ""):
        if teken in GSM_TEKENS:
            uit.append(teken)
            continue
        if teken == "€":
            uit.append("EUR")
            continue
        basis = "".join(
            t for t in unicodedata.normalize("NFKD", teken) if not unicodedata.combining(t)
        )
        uit.append("".join(t for t in basis if t in GSM_TEKENS) or ("-" if teken in "–—" else " "))
    return re.sub(r"[ \t]+", " ", "".join(uit))


def passend(voor, midden="", na="", maximum=MAX_TEKENS):
    """Eén sms: voor + midden + na. Is het te lang, dan wordt het midden ingekort."""
    voor, midden, na = sms_tekens(voor), sms_tekens(midden), sms_tekens(na)
    ruimte = maximum - len(voor) - len(na)
    if len(midden) > ruimte:
        midden = midden[: max(ruimte - 3, 0)].rstrip() + "..." if ruimte > 3 else ""
    return (voor + midden + na).strip()[:maximum]


def verstuur_sms(instellingen, tekst):
    """Eén sms naar alle ontvangers. Geeft een fout door als het niet lukt."""
    tekst = passend(tekst)
    bericht = {
        "messages": {
            "authentication": {"producttoken": instellingen["token"]},
            "msg": [
                {
                    "allowedChannels": ["SMS"],
                    "from": instellingen["afzender"],
                    "to": [{"number": n} for n in instellingen["ontvangers"]],
                    "body": {"type": "auto", "content": tekst},
                }
            ],
        }
    }
    verzoek = urllib.request.Request(
        CM_ADRES,
        data=json.dumps(bericht).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(verzoek, timeout=20) as antwoord:
            inhoud = antwoord.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as fout:
        inhoud = fout.read().decode("utf-8", "replace")
        raise RuntimeError(f"sms niet verstuurd ({fout.code}): {_uitleg(inhoud)}") from None
    try:
        gegevens = json.loads(inhoud)
    except ValueError:
        return
    if gegevens.get("errorCode"):
        raise RuntimeError(f"sms niet verstuurd: {_uitleg(inhoud)}")


def _uitleg(inhoud):
    try:
        gegevens = json.loads(inhoud)
    except ValueError:
        return inhoud[:200]
    delen = [str(gegevens.get("details") or "")]
    for m in gegevens.get("messages") or []:
        if m.get("messageDetails"):
            delen.append(f"{m.get('to', '')}: {m['messageDetails']}")
    return "; ".join(d for d in delen if d)[:300]
