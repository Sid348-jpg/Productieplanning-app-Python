"""Geplande uren per week en machine bewaren (voorbeelddata), en de kengetallen van Machinebenutting."""
import datetime as dt

from utils import planning_historie as ph
from utils.benutting_kpi import kengetallen, totaal


def plan(week, plaats, uren):
    return {"week": week, "plaats": plaats, "uren": uren}


def test_week_code_en_week_plus():
    assert ph.week_code("2026-5") == "2026-05"
    assert ph.week_code("2026-W05") == "2026-05"
    assert ph.week_code("rommel") is None
    assert ph.huidige_week(dt.date(2026, 12, 19)) == "2026-51"
    assert ph.week_plus("2026-51", 3) == "2027-01"  # 2026 heeft 53 weken
    assert ph.week_plus("2027-01", -1) == "2026-53"


def test_uren_per_week_plaats_telt_op_en_zet_plaats_om():
    lijst = [plan("2026-51", "DR0041", 10), plan("2026-51", "DR0042", 5), plan("2026-52", "DR0042", "7")]
    uit = ph.uren_per_week_plaats(lijst, lambda p: "DR0042" if p == "DR0041" else p)
    assert uit == {("2026-51", "DR0042"): 15.0, ("2026-52", "DR0042"): 7.0}


def test_eerste_import_legt_huidige_en_toekomstige_weken_vast():
    nieuw = [plan("2026-50", "FR001", 9), plan("2026-51", "FR001", 8), plan("2026-52", "FR001", 6)]
    hist = ph.nieuwe_historie(None, nieuw, "2026-51")
    # Afgelopen week van vóór het bewaren wordt niet verzonnen
    assert {(r["week"], r["uren"]) for r in hist} == {("2026-51", 8.0), ("2026-52", 6.0)}


def test_huidige_week_blijft_vast_en_toekomst_wordt_vervangen():
    oud = [plan("2026-50", "FR001", 40), plan("2026-51", "FR001", 30), plan("2026-52", "FR001", 20)]
    # Later in de week is er al gemaakt (staat niet meer in de planning); week 52 is verschoven
    nieuw = [plan("2026-51", "FR001", 5), plan("2026-52", "FR001", 25), plan("2027-01", "FR001", 12)]
    hist = ph.nieuwe_historie(oud, nieuw, "2026-51")
    per_week = {r["week"]: r["uren"] for r in hist}
    assert per_week == {"2026-50": 40, "2026-51": 30, "2026-52": 25.0, "2027-01": 12.0}


def test_gepland_voor_week_bronnen():
    hist = [plan("2026-50", "FR001", 40), plan("2026-51", "FR001", 30)]
    live = [plan("2026-51", "FR001", 5), plan("2026-52", "FR001", 25)]
    assert ph.gepland_voor_week("2026-50", hist, live, "2026-51") == ({"FR001": 40}, "historie")
    assert ph.gepland_voor_week("2026-51", hist, live, "2026-51") == ({"FR001": 30}, "historie")
    assert ph.gepland_voor_week("2026-52", hist, live, "2026-51") == ({"FR001": 25.0}, "actueel")
    # Huidige week zonder bewaarde planning: de planning van nu
    assert ph.gepland_voor_week("2026-51", [], live, "2026-51") == ({"FR001": 5.0}, "actueel")
    # Afgelopen week zonder bewaarde planning: onbekend
    assert ph.gepland_voor_week("2026-49", hist, live, "2026-51") == ({}, None)


def test_kengetallen():
    k = kengetallen(40, 46, 38)
    assert round(k["belading"], 1) == 115.0
    assert round(k["benutting"], 1) == 95.0
    assert round(k["planbetrouwbaarheid"], 1) == 82.6
    assert kengetallen(0, 0, 3)["belading"] is None  # geen capaciteit
    assert kengetallen(40, 0, 3)["planbetrouwbaarheid"] is None  # niets gepland
    assert kengetallen(40, 46, 38, plan_vergelijkbaar=False)["planbetrouwbaarheid"] is None


def test_totaal_reservemachine_telt_met_uren_maar_niet_met_capaciteit():
    regels = [
        {"week_capa": 40, "gepland": 30, "uren": 20, "reserve": False},
        {"week_capa": 40, "gepland": 10, "uren": 10, "reserve": True},
    ]
    t = totaal(regels)
    assert (t["capaciteit"], t["gepland"], t["geproduceerd"]) == (40, 40, 30)
    assert t["belading"] == 100 and t["benutting"] == 75 and t["planbetrouwbaarheid"] == 75


def test_achterstand_is_alles_voor_de_huidige_week():
    lijst = [plan("2026-21", "FR001", 4), plan("2026-50", "FR001", 6), plan("2026-50", "FR002", 1),
             plan("2026-51", "FR001", 30), plan("2026-52", "FR001", 9)]
    uren, aantal = ph.achterstand_per_plaats(lijst, "2026-51")
    assert uren == {"FR001": 10.0, "FR002": 1.0} and aantal == 3


def test_totaal_met_achterstand():
    regels = [{"week_capa": 40, "gepland": 30, "uren": 20, "achterstand": 10},
              {"week_capa": 40, "gepland": 20, "uren": 20, "achterstand": 0}]
    t = totaal(regels)
    assert t["achterstand"] == 10 and t["belading_incl_achterstand"] == 75 and t["belading"] == 62.5
