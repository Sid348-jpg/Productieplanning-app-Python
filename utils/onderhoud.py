"""
Wekelijks onderhoud: rekenregels zonder database (makkelijk te testen).

- weekcode van een datum
- controle van een ingevulde afvinklijst
- kleur van een machine (laatste controle, en of de storing al opgelost is)
- wie wanneer een mail (en sms / pushmelding) moet krijgen (oranje 1 keer, rood dagelijks)
"""
from datetime import date

from data.onderhoud import (
    GROEN,
    HYDRAULIEK_MAX,
    KOELVLOEISTOF_MAX,
    ORANJE,
    PUNT_MET_NIVEAU,
    PUNT_MET_WAARDE,
    ROOD,
)
from utils.sms import passend


def week_code(datum):
    """ISO-week als tekst, bijv. 2026-W49."""
    jaar, week, _ = datum.isocalendar()
    return f"{jaar}-W{week:02d}"


def controleer_invulling(punten, afgevinkt, koelvloeistof, hydrauliek, status, toelichting, door):
    """
    Geeft een foutmelding (tekst) of None als alles goed is ingevuld.
    punten: lijst (sleutel, titel, uitleg); afgevinkt: set met sleutels.
    """
    sleutels = [p[0] for p in punten]
    if not str(door or "").strip():
        return "Vul in wie de controle heeft gedaan."
    if PUNT_MET_WAARDE in sleutels:
        if koelvloeistof is None or not 0 < float(koelvloeistof) <= KOELVLOEISTOF_MAX:
            return f"Vul de concentratie van de koelvloeistof in (meer dan 0, hooguit {KOELVLOEISTOF_MAX}%)."
    if PUNT_MET_NIVEAU in sleutels:
        if hydrauliek is None or not 0 < float(hydrauliek) <= HYDRAULIEK_MAX:
            return f"Vul het niveau van de hydrauliekolie in (meer dan 0, hooguit {HYDRAULIEK_MAX}%)."
    if status not in (GROEN, ORANJE, ROOD):
        return "Kies de status van de machine: groen, oranje of rood."
    niet_gedaan = [p[1] for p in punten if p[0] not in afgevinkt]
    if status == GROEN and niet_gedaan:
        return (
            "Groen kan alleen als alle punten zijn afgevinkt. Nog open: "
            + ", ".join(niet_gedaan)
            + ". Kies anders oranje of rood en schrijf erbij wat er is."
        )
    if status in (ORANJE, ROOD) and not str(toelichting or "").strip():
        return "Schrijf bij oranje of rood op wat er aan de hand is."
    return None


def laatste_controle(controles, machine):
    """De nieuwste controle van een machine (of None)."""
    eigen = [c for c in controles if c.get("machine") == machine]
    if not eigen:
        return None
    return max(eigen, key=lambda c: str(c.get("ingevuld_op") or ""))


def storing_open(controle, storingen_per_id):
    """Is de storing die bij deze (rode) controle hoort nog niet opgelost?"""
    storing = storingen_per_id.get(str(controle.get("storing_id"))) if controle else None
    return storing is None or storing.get("status") != "Opgelost"


def machine_kleur(controle, storingen_per_id):
    """
    Kleur van een machine op het scherm:
    - geen controle: None (grijs)
    - rood waarvan de storing is opgelost: groen
    - anders de status van de laatste controle
    """
    if not controle:
        return None
    status = controle.get("status")
    if status == ROOD and controle.get("storing_id") and not storing_open(controle, storingen_per_id):
        return GROEN
    return status


def rood_herinnering_nodig(controle, storingen_per_id, vandaag):
    """Rood: elke dag een mail tot iemand 'monteur ingezet' meldt
    (of de storing in behandeling / opgelost is)."""
    if not controle or controle.get("status") != ROOD:
        return False
    if controle.get("monteur_ingezet_op"):
        return False
    storing = storingen_per_id.get(str(controle.get("storing_id")))
    if storing and storing.get("status") in ("In behandeling", "Opgelost"):
        return False
    laatste = controle.get("laatste_mail_op")
    return not laatste or str(laatste)[:10] < vandaag.isoformat()


def oranje_mail_nodig(controle):
    """Oranje: één keer een mail."""
    return bool(controle) and controle.get("status") == ORANJE and not controle.get("laatste_mail_op")


def mail_tekst(controle, app_url=""):
    """Onderwerp en tekst van de mail bij oranje of rood."""
    machine = controle.get("machine", "")
    plaats = controle.get("bewerkingsplaats", "")
    toelichting = str(controle.get("toelichting") or "").strip()
    risico = str(controle.get("risico") or "").strip()
    door = controle.get("ingevuld_door", "")
    if controle.get("status") == ROOD:
        onderwerp = f"ROOD: {machine} staat stil, monteur nodig"
        kop = (
            f"Bij het wekelijks onderhoud is {machine} ({plaats}) op ROOD gezet: "
            "de machine staat stil en er moet een monteur bij komen."
        )
        slot = (
            "Je krijgt deze mail elke dag opnieuw tot iemand in de app op "
            "'Monteur ingezet' klikt (pagina Onderhoud > Wekelijks onderhoud)."
        )
    else:
        onderwerp = f"ORANJE: {machine} heeft aandacht nodig"
        kop = (
            f"Bij het wekelijks onderhoud is {machine} ({plaats}) op ORANJE gezet: "
            "er moet iets gemaakt worden, de machine kan wel doordraaien."
        )
        slot = "Je krijgt hierover één mail."
    regels = [kop, "", f"Wat is er aan de hand: {toelichting or '-'}"]
    if risico:
        regels.append(f"Kan later problemen geven: {risico}")
    regels += [f"Gemeld door: {door}", f"Week: {controle.get('week', '')}", "", slot]
    if app_url:
        regels.append(app_url)
    return onderwerp, "\n".join(regels)


def melding_tekst(controle):
    """Titel, tekst en prioriteit van de pushmelding (ntfy) bij oranje of rood.
    Zelfde tekst als de mail; de link naar de app zit in de melding zelf (tikken)."""
    titel, tekst = mail_tekst(controle)
    if controle.get("status") == ROOD:
        return titel, tekst, 5, ["rotating_light"]
    return titel, tekst, 3, ["warning"]


def sms_tekst(controle):
    """Kort sms'je (1 sms) naast de mail bij oranje of rood."""
    machine = controle.get("machine", "")
    toelichting = str(controle.get("toelichting") or "").strip()
    if toelichting and toelichting[-1] not in ".!?":
        toelichting += "."
    if controle.get("status") == ROOD:
        voor = f"ROOD: {machine} staat stil, monteur nodig. "
        na = " Klik in de app op Monteur ingezet als het geregeld is."
    else:
        voor = f"ORANJE: {machine} heeft aandacht nodig. "
        na = " Zie de mail of de app (Onderhoud)."
    return passend(voor, toelichting, na)


def vandaag():
    return date.today()
