"""
Geplande uren per week en machine, voor Machinebenutting (belading en planbetrouwbaarheid).

De weekbezetting (WB_WEEKBEZ) wordt bij elke import helemaal vervangen, en bewerkingen die klaar
zijn verdwijnen eruit. Daarom bewaren we bij elke import apart wat er per week en machine gepland
stond (Supabase, tabel "gegevens", rij "planning_historie"):
- toekomstige weken: telkens vervangen door de nieuwste planning;
- de huidige week: vastgelegd bij de eerste import in die week (daarna niet meer aangepast);
- weken die voorbij zijn: blijven zoals ze waren.
Zo vergelijk je een afgelopen week met wat er toen gepland stond.
"""

import datetime as dt
import re

NAAM = "planning_historie"
WEKEN_VOORUIT = 8  # zoveel weken vooruit staan in de weekkeuze van Machinebenutting


def week_code(waarde):
    """'2026-5', '2026-W05' of '2026 05' -> '2026-05'. Onbekend: None."""
    gevonden = re.match(r"\s*(\d{4})\D*(\d{1,2})\s*$", str(waarde or ""))
    if not gevonden:
        return None
    return f"{int(gevonden.group(1))}-{int(gevonden.group(2)):02d}"


def huidige_week(vandaag=None):
    jaar, week, _ = (vandaag or dt.date.today()).isocalendar()
    return f"{jaar}-{week:02d}"


def week_plus(week, aantal):
    """De week 'aantal' weken later (of eerder bij een negatief getal): '2026-51', 3 -> '2027-02'."""
    jaar, nummer = (int(d) for d in week_code(week).split("-"))
    maandag = dt.date.fromisocalendar(jaar, nummer, 1) + dt.timedelta(weeks=aantal)
    return huidige_week(maandag)


def uren_per_week_plaats(weekbezetting, juiste_plaats=lambda p: p):
    """Geplande uren per (week, bewerkingsplaats) uit de weekbezetting."""
    uitkomst = {}
    for r in weekbezetting or []:
        week = week_code(r.get("week"))
        plaats = juiste_plaats(str(r.get("plaats") or "").strip())
        try:
            uren = float(r.get("uren") or 0)
        except (TypeError, ValueError):
            uren = 0.0
        if week and plaats:
            uitkomst[(week, plaats)] = uitkomst.get((week, plaats), 0.0) + uren
    return uitkomst


def nieuwe_historie(oud, weekbezetting, huidige, juiste_plaats=lambda p: p):
    """
    De bewaarde planning na een import: lijst met {"week", "plaats", "uren"}.
    Oude weken tot en met de huidige blijven staan; toekomstige weken komen uit de nieuwe planning;
    de huidige week wordt alleen toegevoegd als die er nog niet in staat.
    """
    huidige = week_code(huidige)
    bewaard = [r for r in (oud or []) if week_code(r.get("week")) and week_code(r["week"]) <= huidige]
    al_vast = {week_code(r["week"]) for r in bewaard}
    nieuw = []
    for (week, plaats), uren in sorted(uren_per_week_plaats(weekbezetting, juiste_plaats).items()):
        if week > huidige or (week == huidige and week not in al_vast):
            nieuw.append({"week": week, "plaats": plaats, "uren": round(uren, 2)})
    return bewaard + nieuw


def gepland_voor_week(week, historie, weekbezetting, huidige, juiste_plaats=lambda p: p):
    """
    Geplande uren per bewerkingsplaats voor een week, en waar ze vandaan komen:
    - "historie": zoals bewaard bij de import (kan vergeleken worden met wat er gemaakt is);
    - "actueel": uit de weekbezetting van nu (toekomstige week, of huidige week zonder bewaarde planning);
    - None: niets bekend (afgelopen week van vóór het bewaren).
    """
    week, huidige = week_code(week), week_code(huidige)
    if week <= huidige:
        bewaard = {}
        for r in historie or []:
            if week_code(r.get("week")) == week:
                plaats = juiste_plaats(str(r.get("plaats") or "").strip())
                bewaard[plaats] = bewaard.get(plaats, 0.0) + float(r.get("uren") or 0)
        if bewaard:
            return bewaard, "historie"
        if week < huidige:
            return {}, None
    actueel = {
        plaats: uren
        for (w, plaats), uren in uren_per_week_plaats(weekbezetting, juiste_plaats).items()
        if w == week
    }
    return actueel, "actueel"


def achterstand_per_plaats(weekbezetting, huidige, juiste_plaats=lambda p: p):
    """
    Achterstand per bewerkingsplaats: alle geplande uren in weken vóór de huidige week
    (uit de planning van nu; gereed gemelde bewerkingen haalt de pagina er eerst uit). Geeft ({plaats: uren}, aantal bewerkingen).
    """
    huidige = week_code(huidige)
    uren, aantal = {}, 0
    for r in weekbezetting or []:
        week = week_code(r.get("week"))
        plaats = juiste_plaats(str(r.get("plaats") or "").strip())
        if week and plaats and week < huidige:
            try:
                uren[plaats] = uren.get(plaats, 0.0) + float(r.get("uren") or 0)
            except (TypeError, ValueError):
                pass
            aantal += 1
    return uren, aantal
