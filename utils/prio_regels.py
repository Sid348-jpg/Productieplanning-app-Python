# Rekenregels van de prio per machine (Prio 1, 2, 3), zonder Streamlit of pandas.
# Gebruikt door utils/prio.py (de planning in de app) en utils/hub_summary.py (de hub),
# zodat beide precies dezelfde rij per machine maken. Regels: zie utils/prio.py en
# Rules/order-priority.md.
import math

GEEN_PRIO = 0
PRIO_WAARDEN = (1, 2, 3)
PLEKKEN = len(PRIO_WAARDEN)
TE_LAAT = 0  # urgentie van een te late bewerking: altijd vóór de voorraadproblemen


def getal(waarde):
    try:
        uitkomst = float(waarde)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(uitkomst) else uitkomst


def urgentie(voorraad, minimum):
    """1 (voorraad 0 of minder), 2 (onder minimum), 3 (op minimum) of None (niet urgent)."""
    voorraad, minimum = getal(voorraad), getal(minimum)
    if voorraad is None or minimum is None or minimum <= 0:
        return None
    if voorraad <= 0:
        return 1
    if voorraad < minimum:
        return 2
    if voorraad == minimum:
        return 3
    return None


def voorraad_per_artikel(voorraad_rijen):
    """Voorraadlijst (gegevens 'voorraad') -> {artikelnummer: (voorraad, minimum)}."""
    uitkomst = {}
    for rij in voorraad_rijen or []:
        artikel = str(rij.get("artikelnummer") or "").strip()
        if artikel:
            uitkomst[artikel] = (rij.get("voorraad"), rij.get("minimum"))
    return uitkomst


def handmatige_prio(regels, sleutel_van):
    """Regels uit order_prio -> {sleutel: rang (0 = geen prio)}.
    sleutel_van(productieordernr, bewerkingsplaats) maakt de sleutel."""
    uitkomst = {}
    for r in regels or []:
        sleutel = sleutel_van(r.get("productieordernr"), r.get("bewerkingsplaats"))
        rang = getal(r.get("prio"))
        if sleutel[0] and sleutel[1] and rang is not None and int(rang) in (GEEN_PRIO,) + PRIO_WAARDEN:
            uitkomst[sleutel] = int(rang)
    return uitkomst


def reden(sleutel, bewerkingen, voorraad, handmatig):
    """Waarom staat een bewerking in de rij: 'vast', TE_LAAT, 1, 2, 3 of None (niet in de rij)."""
    rang = handmatig.get(sleutel)
    if rang == GEEN_PRIO:
        return None
    if rang:
        return "vast"
    artikel, _, te_laat = bewerkingen[sleutel]
    if te_laat:
        return TE_LAAT
    gegevens = voorraad.get(artikel)
    return urgentie(*gegevens) if gegevens else None


def rijen_uit_bewerkingen(bewerkingen, voorraad, handmatig):
    """
    bewerkingen: {sleutel: (artikel, vroegste start, te_laat)} van bewerkingen die niet gereed
    zijn; sleutel = (productieordernr, bewerkingsplaats). Starts moeten onderling te vergelijken
    zijn (geen start = heel laat). voorraad: voorraad_per_artikel; handmatig: handmatige_prio.
    Geeft {plaats: [sleutel, ...]}: de rij per machine, de belangrijkste eerst.
    """
    vast, automatisch = {}, {}
    for sleutel, (_, start, _) in bewerkingen.items():
        waarom = reden(sleutel, bewerkingen, voorraad, handmatig)
        if waarom is None:
            continue
        if waarom == "vast":
            vast.setdefault(sleutel[1], []).append((handmatig[sleutel], start, sleutel))
        else:
            automatisch.setdefault(sleutel[1], []).append((waarom, start, sleutel))

    rijen = {}
    for plaats in set(vast) | set(automatisch):
        rijen[plaats] = [s for *_, s in sorted(vast.get(plaats, []))] + [
            s for *_, s in sorted(automatisch.get(plaats, []))
        ]
    return rijen


def prio_per_bewerking(rijen):
    """{plaats: rij} -> {sleutel: 1/2/3} voor de eerste drie van elke rij."""
    return {
        sleutel: plek
        for rij in rijen.values()
        for plek, sleutel in enumerate(rij[:PLEKKEN], start=1)
    }
