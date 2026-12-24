"""
Pushmelding (ntfy, zie utils/ntfy.py) als er een bak met een order op de parkeerplaats vertanden wordt gezet
(plekken HALF-01.. en P200-1.., na het draaien). De vertanders zien dan dat de order klaar ligt (pull in plaats van push).

Zelfde kanaal als de gereed-melding (NTFY_KANAAL_GEREED in de secrets, nooit in de code). Ontbreekt het kanaal,
dan gaat er geen melding (geen fout).

Eén melding bij het neerzetten. Zolang de bak blijft staan stuurt vertand_herinnering.py (Windows Taakplanner,
elke werkdag om 7 uur) om de 2 dagen één overzicht.
"""
import datetime as dt

from utils.gereed_melding import KOLOMMEN_HERINNERING, NTFY_KANAAL, binnen_werktijd
from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding
from utils.plek_orders import PARK_VERTANDEN, duur_tekst, naar_tijd, plek_status

HERINNERING_DAGEN = 2
MAX_REGELS = 15


def is_vertand_plek(code):
    """Parkeerplaats vertanden (HALF-.. en P200-..): daar gaat een melding naar de vertanders."""
    return plek_status(code) == PARK_VERTANDEN


def melding_tekst(code, artikel, po_nummer, aantal, door=""):
    """Titel en tekst van de melding bij het neerzetten."""
    bakken = f"{int(aantal)} bak" + ("ken" if int(aantal) != 1 else "")
    titel = f"Klaar om te vertanden: {bakken} op {code}"
    regels = [
        f"Order {po_nummer}" if po_nummer else "",
        f"Artikel {artikel}" if artikel else "",
        f"Neergezet door {door}" if door else "",
        "",
        "Pak de order op en start hem in de app (Productieplanning, Klaar om te vertanden).",
    ]
    return titel, "\n".join(r for i, r in enumerate(regels) if r or i == 3)


def stuur_melding(geheim, code, artikel, po_nummer, aantal, door=""):
    """Stuurt de melding. True = verstuurd, False = geen kanaal ingesteld. Een fout van de server gaat door."""
    instellingen = ntfy_instellingen(geheim, NTFY_KANAAL)
    if instellingen is None:
        return False
    verstuur_melding(instellingen, *melding_tekst(code, artikel, po_nummer, aantal, door), NORMAAL, ("gear",))
    return True


def _dagen_geleden(geplaatst, nu):
    """Hele kalenderdagen sinds het neerzetten (lokale tijd van nu)."""
    return (nu.date() - geplaatst.astimezone(nu.tzinfo).date()).days


def herinnering_dag(dagen, nu):
    """
    Afgesproken: de 1e melding bij het neerzetten, daarna om de 2 dagen (na 2, 4, 6, ... dagen).
    Er draait alleen op werkdagen een controle: op maandag tellen zaterdag en zondag mee, zodat een
    herinnering uit het weekend niet verloren gaat.
    """
    def aan_de_beurt(d):
        return d >= HERINNERING_DAGEN and d % HERINNERING_DAGEN == 0

    return aan_de_beurt(dagen) or (nu.weekday() == 0 and (aan_de_beurt(dagen - 1) or aan_de_beurt(dagen - 2)))


def te_melden(rijen, nu):
    """Bakken op de parkeerplaats vertanden waar nu een herinnering voor moet. Langst staande eerst."""
    gekozen = []
    for rij in rijen:
        geplaatst = naar_tijd(rij.get("bijgewerkt"))
        if is_vertand_plek(rij.get("locatie", "")) and geplaatst and herinnering_dag(_dagen_geleden(geplaatst, nu), nu):
            gekozen.append(rij)
    laatst = dt.datetime.max.replace(tzinfo=dt.timezone.utc)
    return sorted(gekozen, key=lambda r: naar_tijd(r.get("bijgewerkt")) or laatst)


def herinnering_tekst(rijen, nu):
    """Titel en tekst van de herinnering (één melding met alle bakken)."""
    bakken = sum(int(r.get("aantal") or 1) for r in rijen)
    titel = f"Herinnering: {bakken} {'bak' if bakken == 1 else 'bakken'} wachten op vertanden"
    regels = []
    for r in rijen[:MAX_REGELS]:
        delen = [r.get("locatie", ""), f"order {r['po_nummer']}" if r.get("po_nummer") else "",
                 f"artikel {r['artikelnummer']}" if r.get("artikelnummer") else ""]
        duur = duur_tekst(r.get("bijgewerkt"), nu)
        regels.append(" · ".join(d for d in delen if d) + (f" (staat er {duur})" if duur else ""))
    if len(rijen) > MAX_REGELS:
        regels.append(f"en nog {len(rijen) - MAX_REGELS}")
    regels += ["", "Pak de order op en start hem in de app (Productieplanning, Klaar om te vertanden)."]
    return titel, "\n".join(regels)


def stuur_herinnering(supabase, geheim, nu):
    """Herinnering sturen als dat nu moet. Geeft het aantal genoemde plekken (0 = niets verstuurd).
    Buiten werktijd of zonder kanaal gaat er niets. Een fout van de server gaat door."""
    instellingen = ntfy_instellingen(geheim, NTFY_KANAAL)
    if instellingen is None or not binnen_werktijd(nu):
        return 0
    rijen = (
        supabase.table("verspaning_dragers").select(KOLOMMEN_HERINNERING)
        .is_("weggehaald_op", "null").or_("locatie.like.HALF-%,locatie.like.P200-%").execute().data or []
    )
    gekozen = te_melden(rijen, nu)
    if gekozen:
        verstuur_melding(instellingen, *herinnering_tekst(gekozen, nu), NORMAAL, ("gear",))
    return len(gekozen)
