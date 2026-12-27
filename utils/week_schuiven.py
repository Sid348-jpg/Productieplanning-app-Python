"""
Uren die niet in een week passen naar voren halen (Productieplanning).

Geldt voor de machines van 60 uur per week en voor DR0042 en DR0043 (twee
machines: samen 120 uur, één order maximaal 60 uur per week). Alleen wat de
app laat zien verandert; in Bemet blijft alles zoals het is.
"""

import datetime as dt
import re

import pandas as pd

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN
from data.machines import MACHINES_PER_PLAATS
from utils.status import GEREED

UREN_PER_MACHINE = 60
# plaats -> uren die er per week in passen
GRENS = {
    b["plaats"]: b["week_capa"]
    for b in BEWERKINGSPLAATSEN
    if not b.get("reserve")
    and (b["week_capa"] == UREN_PER_MACHINE or b["plaats"] in MACHINES_PER_PLAATS)
}


def _week_ervoor(code):
    jaar, week = map(int, code.split("-"))
    vorige = dt.date.fromisocalendar(jaar, week, 1) - dt.timedelta(weeks=1)
    jaar, week, _ = vorige.isocalendar()
    return f"{jaar}-{week:02d}"


def achterstand_zonder_gereed(planning, huidige_week):
    """Gereed gemelde bewerkingen zijn geen achterstand meer: hun uren in weken vóór de huidige
    week worden 0 (de regel zelf blijft staan). Uren vanaf de huidige week blijven gelijk."""
    klaar = (planning["app_status"] == GEREED) & (planning["week"].astype(str) < huidige_week)
    planning = planning.copy()
    planning["uren"] = planning["uren"].mask(klaar, 0)
    return planning


def schuif_uren(planning, huidige_week):
    """
    planning: regels met plaats, productienummer, artikel, week ("JJJJ-WW"), uren,
    app_status en start_volgend. Geeft (nieuwe planning, info), met info per
    (plaats, productienummer, artikel):
    {"naar_voren": {oorspronkelijke week: uren}, "te_laat": uren}.

    - Per week blijven de orders met de laatste startdatum volgend staan.
    - Wat niet past gaat naar de dichtstbijzijnde eerdere week met ruimte
      (nooit later, nooit vóór de huidige week).
    - Past het nergens, dan komt het in de huidige week ("niet op tijd haalbaar").
    - Achterstand en gereed gemelde bewerkingen blijven staan.
    """
    nieuw = planning.reset_index(drop=True)
    info = {}
    weken_ok = nieuw["week"].astype(str).map(lambda w: bool(re.fullmatch(r"\d{4}-\d{2}", w)))
    doet_mee = nieuw["plaats"].isin(GRENS) & weken_ok & (nieuw["week"].astype(str) >= huidige_week)
    if not doet_mee.any():
        return nieuw, info

    regels = []  # nieuwe regels
    for plaats, deel in nieuw[doet_mee].groupby("plaats"):
        grens = GRENS[plaats]
        gebruikt = {}  # week -> uren
        per_order = {}  # (order, week) -> uren

        def plaats_uren(order, week, uren):
            ruimte = min(grens - gebruikt.get(week, 0),
                         UREN_PER_MACHINE - per_order.get((order, week), 0))
            past = max(0, min(uren, ruimte))
            gebruikt[week] = gebruikt.get(week, 0) + past
            per_order[(order, week)] = per_order.get((order, week), 0) + past
            return past

        def zet(rij, week, uren):
            if uren > 0.001:
                regels.append({**rij, "week": week, "uren": uren})

        rijen = deel.to_dict("records")
        # Eerst gereed (ligt vast), dan per week de laatste startdatum volgend eerst
        rijen.sort(key=lambda r: (
            r["app_status"] != GEREED,
            -(r["start_volgend"].toordinal() if pd.notna(r["start_volgend"]) else 10**7),
        ))
        over = []
        for rij in rijen:
            order = (str(rij["productienummer"]), str(rij["artikel"]))
            if rij["app_status"] == GEREED:
                gebruikt[rij["week"]] = gebruikt.get(rij["week"], 0) + rij["uren"]
                regels.append(rij)
                continue
            past = plaats_uren(order, rij["week"], rij["uren"])
            zet(rij, rij["week"], past)
            if rij["uren"] - past > 0.001:
                over.append((rij, order, rij["uren"] - past))

        # Wat niet paste: vroegste week eerst, naar de dichtstbijzijnde eerdere week
        for rij, order, rest in sorted(over, key=lambda o: o[0]["week"]):
            gegevens = info.setdefault((plaats, *order), {"naar_voren": {}, "te_laat": 0})
            week = rij["week"]
            while rest > 0.001 and week > huidige_week:
                week = _week_ervoor(week)
                past = plaats_uren(order, week, rest)
                zet(rij, week, past)
                if past > 0:
                    van = gegevens["naar_voren"]
                    van[rij["week"]] = van.get(rij["week"], 0) + past
                    rest -= past
            if rest > 0.001:
                zet(rij, huidige_week, rest)
                gegevens["te_laat"] += rest

    uit = pd.concat(
        [nieuw[~doet_mee], pd.DataFrame(regels, columns=nieuw.columns)], ignore_index=True
    )
    return uit, info
