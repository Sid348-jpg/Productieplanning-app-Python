"""
Pushmelding (ntfy, zie utils/ntfy.py) als er een De Gier-bak op de parkeerplaats gereed product wordt gezet
(plekken GEREED-1.., onder de Emag op de plattegrond). De vaste controleurs controleren daar het aantal en
de waskwaliteit en zetten de bak daarna op de voorraad.

Instelling in de secrets (.streamlit/secrets.toml en de secrets van Streamlit Cloud, nooit in de code):
    NTFY_KANAAL_GEREED = "..."   # lange, onraadbare kanaalnaam; de controleurs abonneren zich hierop
Ontbreekt het kanaal, dan gaat er geen melding (geen fout).

Zolang een bak blijft staan, stuurt gereed_herinnering.py (Windows Taakplanner) herinneringen.
"""
import datetime as dt

from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding
from utils.plek_orders import duur_tekst, naar_tijd
from utils.stelling_indeling import is_gereed_plek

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
        "Daarna in de app (Dashboard) op de plek op \"Naar voorraad\" tikken.",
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


# ---------------------------------------------------------------------------
# Herinnering zolang een bak blijft staan (gereed_herinnering.py, via de Windows Taakplanner)
# ---------------------------------------------------------------------------
# Afgesproken: ma t/m vr om 7, 9, 11, 13 en 15 uur. Om 7 uur een ochtendoverzicht met alle bakken
# die er nog staan; daarna een herinnering voor bakken die er al minstens 2 uur staan.
HERINNERING_UREN = 2
WERKDAGEN = range(0, 5)        # maandag t/m vrijdag
BEGIN_UUR, EIND_UUR = 7, 16    # alleen tussen 7:00 en 16:00
OCHTEND_UUR = 7
KOLOMMEN_HERINNERING = "locatie, artikelnummer, po_nummer, aantal, bijgewerkt"


def binnen_werktijd(nu):
    """True op werkdagen tussen 7:00 en 16:00 (lokale tijd van de pc)."""
    return nu.weekday() in WERKDAGEN and BEGIN_UUR <= nu.hour < EIND_UUR


def te_melden(rijen, nu):
    """Bakken op de parkeerplaats gereed product waar een melding voor moet: om 7 uur alle,
    anders alleen die er al minstens HERINNERING_UREN staan. Langst staande eerst."""
    ochtend = nu.hour == OCHTEND_UUR
    grens = nu - dt.timedelta(hours=HERINNERING_UREN)
    gekozen = []
    for rij in rijen:
        if not is_gereed_plek(rij.get("locatie", "")):
            continue
        geplaatst = naar_tijd(rij.get("bijgewerkt"))
        if ochtend or (geplaatst and geplaatst <= grens):
            gekozen.append(rij)
    oudste = dt.datetime.max.replace(tzinfo=dt.timezone.utc)
    return sorted(gekozen, key=lambda r: naar_tijd(r.get("bijgewerkt")) or oudste)


def herinnering_tekst(rijen, nu):
    """Titel en tekst van de herinnering (één melding met alle bakken)."""
    bakken = sum(int(r.get("aantal") or 1) for r in rijen)
    woord = "bak" if bakken == 1 else "bakken"
    if nu.hour == OCHTEND_UUR:
        titel = f"Ochtendoverzicht gereed product: {bakken} {woord} te controleren"
    else:
        titel = f"Herinnering: {bakken} {woord} gereed product staan al {HERINNERING_UREN} uur of langer"
    regels = []
    for r in rijen[:15]:
        delen = [r.get("locatie", ""), f"order {r['po_nummer']}" if r.get("po_nummer") else "",
                 f"artikel {r['artikelnummer']}" if r.get("artikelnummer") else ""]
        duur = duur_tekst(r.get("bijgewerkt"), nu)
        regel = " · ".join(d for d in delen if d)
        regels.append(regel + (f" (staat er {duur})" if duur else ""))
    if len(rijen) > 15:
        regels.append(f"en nog {len(rijen) - 15}")
    regels += ["", "Controleer het aantal en de waskwaliteit en zet de bakken op de voorraad.",
               "Daarna in de app (Dashboard) op de plek op \"Naar voorraad\" tikken."]
    return titel, "\n".join(regels)


def stuur_herinnering(supabase, geheim, nu):
    """Herinnering sturen als dat nu moet. Geeft het aantal genoemde plekken (0 = niets verstuurd).
    Buiten werktijd of zonder kanaal gaat er niets. Een fout van de server gaat door."""
    instellingen = ntfy_instellingen(geheim, NTFY_KANAAL)
    if instellingen is None or not binnen_werktijd(nu):
        return 0
    rijen = (
        supabase.table("verspaning_dragers").select(KOLOMMEN_HERINNERING)
        .is_("weggehaald_op", "null").like("locatie", "GEREED-%").execute().data or []
    )
    gekozen = te_melden(rijen, nu)
    if gekozen:
        verstuur_melding(instellingen, *herinnering_tekst(gekozen, nu), NORMAAL, ("package",))
    return len(gekozen)
