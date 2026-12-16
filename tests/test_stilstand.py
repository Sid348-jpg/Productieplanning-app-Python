import datetime as dt

import pytest

from utils.stilstand import (
    aandeel_machines,
    lokale_tijd,
    met_kosten,
    per_maand,
    per_plaats,
    periode_start,
    stilstand_regels,
)

NU = dt.datetime(2026, 12, 1, 12, 0)  # dinsdag


def _melding(**velden):
    basis = {"id": 1, "bewerkingsplaats": "DR004", "machine": "DR004", "soort": "Storing",
             "status": "Opgelost"}
    return {**basis, **velden}


def test_lokale_tijd_naar_nederlandse_tijd():
    assert lokale_tijd("2026-11-03T06:00:00+00:00") == dt.datetime(2026, 11, 3, 7, 0)
    assert lokale_tijd("2026-07-01T06:00:00Z") == dt.datetime(2026, 7, 1, 8, 0)
    assert lokale_tijd(None) is None
    assert lokale_tijd("onzin") is None


def test_alleen_werktijd_telt():
    # Dinsdag 06:00 tot woensdag 06:00: één werkdag (06:00-22:45 min 2 uur pauze = 14,75 uur)
    m = _melding(start_tijd="2026-11-03T06:00:00+01:00", eind_tijd="2026-11-04T06:00:00+01:00")
    assert stilstand_regels([m], NU)[0]["uren"] == pytest.approx(14.75)


def test_weekend_telt_niet():
    m = _melding(start_tijd="2026-11-07T08:00:00+01:00", eind_tijd="2026-11-08T20:00:00+01:00")
    assert stilstand_regels([m], NU)[0]["uren"] == 0


def test_vrije_dag_telt_niet():
    m = _melding(start_tijd="2026-11-03T06:00:00+01:00", eind_tijd="2026-11-04T06:00:00+01:00")
    assert stilstand_regels([m], NU, vrije_dagen={dt.date(2026, 11, 3)})[0]["uren"] == 0


def test_open_melding_telt_tot_nu():
    m = _melding(start_tijd="2026-12-01T08:00:00+01:00", eind_tijd=None)
    regel = stilstand_regels([m], NU)[0]
    assert regel["open"] is True
    # 08:00-12:00 = 4 uur binnen het venster × factor (14,75 / 16,75)
    assert regel["uren"] == pytest.approx(4 * 14.75 / 16.75)


def test_gepland_onderhoud_in_de_toekomst_telt_nog_niet():
    m = _melding(soort="Onderhoud", start_tijd="2026-12-08T06:00:00+01:00",
                 eind_tijd="2026-12-08T22:45:00+01:00")
    assert stilstand_regels([m], NU)[0]["uren"] == 0


def test_periode_knipt_af():
    m = _melding(start_tijd="2026-10-30T06:00:00+01:00", eind_tijd="2026-11-03T06:00:00+01:00")
    vanaf = periode_start("Deze maand", dt.datetime(2026, 11, 20))  # 1 november = zondag
    # vrijdag 30-10 valt buiten de periode; maandag 2 november telt (14,75 uur)
    assert stilstand_regels([m], NU, vanaf)[0]["uren"] == pytest.approx(14.75)


def test_onbekende_soort_of_zonder_start_overslaan():
    assert stilstand_regels([_melding(soort="Iets", start_tijd="2026-11-03T06:00:00+01:00")], NU) == []
    assert stilstand_regels([_melding(start_tijd=None)], NU) == []


def test_aandeel_dr0042_een_machine_is_de_helft():
    assert aandeel_machines("DR0042", "Sprint 65-2") == 0.5
    assert aandeel_machines("DR0042", "Beide") == 1
    assert aandeel_machines("DR004", "DR004") == 1


def test_kosten_en_per_plaats():
    meldingen = [
        _melding(start_tijd="2026-11-03T06:00:00+01:00", eind_tijd="2026-11-04T06:00:00+01:00"),
        _melding(id=2, soort="Onderhoud", start_tijd="2026-11-10T06:00:00+01:00",
                 eind_tijd="2026-11-11T06:00:00+01:00"),
        _melding(id=3, bewerkingsplaats="DR0042", machine="Sprint 65-3",
                 start_tijd="2026-11-03T06:00:00+01:00", eind_tijd="2026-11-04T06:00:00+01:00"),
        _melding(id=4, bewerkingsplaats="FR003", machine="FR003",
                 start_tijd="2026-11-03T06:00:00+01:00", eind_tijd="2026-11-04T06:00:00+01:00"),
    ]
    regels = met_kosten(stilstand_regels(meldingen, NU), {"DR004": 100, "DR0042": 80})
    assert regels[0]["kosten"] == pytest.approx(1475)
    assert regels[2]["kosten"] == pytest.approx(14.75 * 0.5 * 80)
    assert regels[3]["kosten"] is None  # geen tarief voor FR003
    plaatsen = {r["plaats"]: r for r in per_plaats(regels)}
    assert plaatsen["DR004"]["Storing_kosten"] == pytest.approx(1475)
    assert plaatsen["DR004"]["Onderhoud_kosten"] == pytest.approx(1475)
    assert plaatsen["DR004"]["totaal_kosten"] == pytest.approx(2950)
    assert plaatsen["FR003"]["zonder_tarief"] is True


def test_per_maand_splitst_over_maanden():
    # Vrijdag 30 oktober 06:00 tot dinsdag 3 november 06:00: vr in oktober, ma in november
    m = _melding(start_tijd="2026-10-30T06:00:00+01:00", eind_tijd="2026-11-03T06:00:00+01:00")
    regels = met_kosten(stilstand_regels([m], NU), {"DR004": 10})
    maanden = {(r["maand"], r["soort"]): r["kosten"] for r in per_maand(regels, NU)}
    assert maanden[("2026-10", "Storing")] == pytest.approx(14.0 * 10)  # vrijdag 06:00-22:00 min pauze
    assert maanden[("2026-11", "Storing")] == pytest.approx(14.75 * 10)


def test_periode_start():
    assert periode_start("Dit jaar", NU) == dt.datetime(2026, 1, 1)
    assert periode_start("Laatste 12 maanden", NU) == dt.datetime(2025, 12, 1)
    assert periode_start("Alles", NU) is None


def test_stil_deze_week_storing_en_gepland_onderhoud():
    from utils.status import stil_deze_week

    def s(soort, status, start, eind, machines):
        return {"soort": soort, "status": status, "start": start, "eind": eind, "machines": machines}

    nu = dt.datetime(2026, 12, 2, 12, 0)  # woensdag
    lijst = [
        s("Storing", "Open", dt.datetime(2026, 12, 2, 8, 0), dt.datetime(2026, 12, 7), ["DR004"]),
        s("Onderhoud", "Open", dt.datetime(2026, 12, 4, 6, 0), dt.datetime(2026, 12, 4, 12, 0), ["FR001"]),
        s("Storing", "Opgelost", dt.datetime(2026, 12, 2, 8, 0), dt.datetime(2026, 12, 3), ["FR002"]),
        s("Onderhoud", "Open", dt.datetime(2026, 12, 1, 6, 0), dt.datetime(2026, 12, 1, 12, 0), ["FR003"]),
        s("Onderhoud", "Open", dt.datetime(2026, 12, 8, 6, 0), dt.datetime(2026, 12, 8, 12, 0), ["VT002"]),
        s("Storing", "Open", dt.datetime(2026, 12, 2, 8, 0), dt.datetime(2026, 12, 7), ["Sprint 65-2"]),
    ]
    assert stil_deze_week(lijst, nu) == {"DR004", "Sprint 65-2"}   # FR001 start pas vrijdag


def test_melding_telt_niet_als_stilstand():
    """Een melding (machine draait door) telt niet mee voor kosten, capaciteit en 'stil'."""
    from utils.status import _nu_in_storing, beschikbaar_deel, stil_deze_week

    m = _melding(soort="Melding", start_tijd="2026-11-03T06:00:00+01:00",
                 eind_tijd="2026-11-04T06:00:00+01:00")
    assert stilstand_regels([m], NU) == []

    def s(soort):
        return {"plaats": "DR004", "machines": ["DR004"], "hele_plaats": True, "soort": soort,
                "status": "Open", "start": dt.datetime(2026, 1, 1), "eind": dt.datetime(2099, 1, 1)}

    nu = dt.datetime(2026, 12, 2, 12, 0)
    assert stil_deze_week([s("Melding")], nu) == set()
    assert beschikbaar_deel("DR004", "2026-49", [s("Melding")]) == 1.0
    assert beschikbaar_deel("DR004", "2026-49", [s("Storing")]) == 0.0
    # Wel zichtbaar als melding (regel boven de planning)
    assert _nu_in_storing([s("Melding")], "Melding") == ({"DR004"}, {"DR004"})
    assert _nu_in_storing([s("Melding")], "Storing") == (set(), set())
