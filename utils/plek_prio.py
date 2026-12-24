"""
Dashboard: welke bakken op een parkeerplaats haast hebben (gekleurde rand met teken).

Parkeerplaatsen: gereed product (GEREED), halffabricaten (HALF), klaar voor P200 (P200) en de bakken bij WAS001.
Per bak telt de eerstvolgende niet gestarte bewerking van zijn order: te laat -> "!", anders de
prio van die bewerking op de machine ("1", "2", "3"). Is er geen volgende bewerking meer, dan:
order te laat -> "!", anders de urgentie van de voorraad van het artikel (zie utils/prio.py).
Zonder Streamlit, zodat het te testen is.
"""

import pandas as pd

from utils.plek_orders import volgende_bewerking
from utils.prio import prio_per_bewerking, rijen_per_machine, urgentie_artikel
from utils.status import GEREED, _huidige_week_code, _order_netjes, _sleutel

ACHTERSTAND = "!"
PARKEERPLEKKEN = ("GEREED-", "HALF-", "P200-", "WAS001-")
VOLGORDE = (ACHTERSTAND, "1", "2", "3")  # meest dringend eerst
# teken -> (kleur van de rand, kleur van het teken); zelfde kleuren als de prio in de planning
STIJL = {
    ACHTERSTAND: ("#D0323A", "#ffffff"),
    "1": ("#D0323A", "#ffffff"),
    "2": ("#f28c28", "#ffffff"),
    "3": ("#f2c200", "#5c4400"),
}


def merk_tekst(merk):
    return "achterstand" if merk == ACHTERSTAND else f"prio {merk}"


def bakken_op_parkeerplaats(inhoud):
    """{locatie: bakken met een PO-nummer} van de parkeerplaatsen."""
    uitkomst = {}
    for locatie, items in (inhoud or {}).items():
        if str(locatie).startswith(PARKEERPLEKKEN):
            if met_po := [i for i in items if str(i.get("po_nummer") or "").strip()]:
                uitkomst[locatie] = met_po
    return uitkomst


def merken_per_locatie(inhoud, planning, starts, voorraad_rijen, handmatig, huidige_week=None):
    """
    {locatie: "!", "1", "2" of "3"} voor de parkeerplaatsen; locaties zonder haast ontbreken.
    planning: uit status_per_bewerking (plaats al goed gezet). starts: order_starts (DataFrame).
    Liggen er meer bakken op een plek, dan wint de dringendste.
    """
    plekken = bakken_op_parkeerplaats(inhoud)
    if not plekken or planning is None or planning.empty:
        return {}
    huidige_week = huidige_week or _huidige_week_code()
    prio = prio_per_bewerking(rijen_per_machine(planning, voorraad_rijen, handmatig, huidige_week))

    gestart = set()
    if starts is not None and not starts.empty and {"productieordernr", "bewerkingsplaats"} <= set(starts.columns):
        if "buiten_status" in starts.columns:
            starts = starts[starts["buiten_status"] != True]
        gestart = {_sleutel(o, p) for o, p in zip(starts["productieordernr"], starts["bewerkingsplaats"])}

    open_bewerkingen, te_laat, order_te_laat = [], set(), set()
    weken = planning["week"].astype(str) if "week" in planning else [""] * len(planning)
    uren = pd.to_numeric(planning["uren"], errors="coerce").fillna(0) if "uren" in planning else [1] * len(planning)
    datums = planning["startVolgend"] if "startVolgend" in planning else [""] * len(planning)
    for order, plaats, status, week, uur, start in zip(
        planning["productienummer"], planning["plaats"], planning["app_status"], weken, uren, datums
    ):
        sleutel = _sleutel(order, plaats)
        if week and week < huidige_week and uur > 0:
            order_te_laat.add(sleutel[0])
            te_laat.add(sleutel)
        if status != GEREED and sleutel not in gestart:
            open_bewerkingen.append((sleutel[0], sleutel, start, week))
    volgende = volgende_bewerking(open_bewerkingen)

    def merk(bak):
        order = _order_netjes(bak.get("po_nummer"))
        if sleutel := volgende.get(order):
            if sleutel in te_laat:
                return ACHTERSTAND
            rang = prio.get(sleutel)
        else:
            if order in order_te_laat:
                return ACHTERSTAND
            rang = urgentie_artikel(bak.get("artikelnummer"), voorraad_rijen)
        return str(rang) if rang else None

    uitkomst = {}
    for locatie, bakken in plekken.items():
        if merken := [m for m in map(merk, bakken) if m]:
            uitkomst[locatie] = min(merken, key=VOLGORDE.index)
    return uitkomst
