"""
Dashboard: welke bakken op een parkeerplaats haast hebben (gekleurde rand met teken).

Parkeerplaatsen: gereed product (GEREED), halffabricaten (HALF), klaar voor P200 (P200) en de bakken bij WAS001.
Per bak telt de eerstvolgende niet gestarte bewerking van zijn order: te laat -> "!", anders de
prio van die bewerking op de machine ("1", "2", "3"). Is er geen volgende bewerking meer, dan:
order te laat -> "!", anders de urgentie van de voorraad van het artikel (zie utils/prio.py).
Bakken in achterstand krijgen per parkeerplaats een volgnummer ("!1" = eerst pakken): zelfde volgorde als
de rij van een machine (utils/prio.py): handmatige prio eerst, dan de vroegste startdatum, "geen prio" achteraan.
Zonder Streamlit, zodat het te testen is.
"""

import datetime as dt

import pandas as pd

from utils.plek_orders import _datum, volgende_bewerking
from utils.prio import GEEN_PRIO, PLEKKEN, prio_per_bewerking, rijen_per_machine, urgentie_artikel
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


def stijl_van(merk):
    return STIJL[ACHTERSTAND if merk.startswith(ACHTERSTAND) else merk]


def merk_tekst(merk):
    """'!2' -> 'achterstand 2', '2' -> 'prio 2'."""
    return f"achterstand {merk[1:]}".strip() if merk.startswith(ACHTERSTAND) else f"prio {merk}"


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
    (merken, achterstand). merken: {locatie: "!1", "!2", ..., "1", "2" of "3"} voor de parkeerplaatsen;
    locaties zonder haast ontbreken. achterstand: {locatie: {ordernummer: (volgnummer, startdatum, plaats)}}
    van de orders in achterstand (plaats leeg als er geen volgende bewerking meer is).
    planning: uit status_per_bewerking (plaats al goed gezet). starts: order_starts (DataFrame).
    Liggen er meer bakken op een plek, dan wint de dringendste.
    """
    plekken = bakken_op_parkeerplaats(inhoud)
    if not plekken or planning is None or planning.empty:
        return {}, {}
    huidige_week = huidige_week or _huidige_week_code()
    prio = prio_per_bewerking(rijen_per_machine(planning, voorraad_rijen, handmatig, huidige_week))

    gestart = set()
    if starts is not None and not starts.empty and {"productieordernr", "bewerkingsplaats"} <= set(starts.columns):
        if "buiten_status" in starts.columns:
            starts = starts[starts["buiten_status"] != True]
        gestart = {_sleutel(o, p) for o, p in zip(starts["productieordernr"], starts["bewerkingsplaats"])}

    open_bewerkingen, te_laat, order_te_laat, begin = [], set(), set(), {}  # begin: vroegste start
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
            _vroegste(begin, sleutel[0], start)
        if status != GEREED and sleutel not in gestart:
            open_bewerkingen.append((sleutel[0], sleutel, start, week))
            _vroegste(begin, sleutel, start)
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

    def beurt(order):
        """Sorteersleutel van een order in achterstand, zoals in de rij van een machine."""
        sleutel = volgende.get(order)
        rang = handmatig.get(sleutel, PLEKKEN + 1)
        return (PLEKKEN + 2 if rang == GEEN_PRIO else rang, begin.get(sleutel or order, dt.date.max), order)

    uitkomst, te_late_orders = {}, {}  # te_late_orders: parkeerplaats (HALF, P200, ...) -> {locatie: orders}
    for locatie, bakken in plekken.items():
        merken = [merk(bak) for bak in bakken]
        if laat := {_order_netjes(b.get("po_nummer")) for b, m in zip(bakken, merken) if m == ACHTERSTAND}:
            te_late_orders.setdefault(str(locatie).split("-")[0], {})[locatie] = laat
        if merken := [m for m in merken if m]:
            uitkomst[locatie] = min(merken, key=VOLGORDE.index)

    achterstand = {}
    for per_locatie in te_late_orders.values():
        rij = sorted(set().union(*per_locatie.values()), key=beurt)
        nummers = {order: nr for nr, order in enumerate(rij, start=1)}
        for locatie, laat in per_locatie.items():
            achterstand[locatie] = {
                o: (nummers[o], begin.get(volgende.get(o) or o), (volgende.get(o) or ("", ""))[1]) for o in laat
            }
            uitkomst[locatie] = f"{ACHTERSTAND}{min(nummers[o] for o in laat)}"
    return uitkomst, achterstand


def _vroegste(begin, sleutel, start):
    if (datum := _datum(start)) and datum < begin.get(sleutel, dt.date.max):
        begin[sleutel] = datum


def achterstand_tekst(achterstand, locatie, po_nummer):
    """'als 2e pakken · geplande start 01-12-2026 op DR004'; leeg als de order niet in achterstand is."""
    gegevens = (achterstand or {}).get(locatie, {}).get(_order_netjes(po_nummer))
    if not gegevens:
        return ""
    nummer, start, plaats = gegevens
    tekst = f"als {nummer}e pakken"
    if start:
        tekst += f" · geplande start {start:%d-%m-%Y}" + (f" op {plaats}" if plaats else "")
    return tekst
