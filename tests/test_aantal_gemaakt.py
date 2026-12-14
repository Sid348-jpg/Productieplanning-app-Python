# Tests voor het aantal gemaakt bij een gestopte bewerking (utils/status.py).
# Alleen verzonnen voorbeeldgetallen, geen echte database.
import pandas as pd

import utils.status as status
from components.order_actie import stop_gegevens
from utils.status import (
    ALLEEN_DEZE_KEER,
    GESTOPT,
    TOTAAL_TOT_NU,
    aantal_deze_keer,
    gemaakt_per_bewerking,
    gestopt_tekst,
)


def test_alleen_deze_keer_wordt_zo_opgeslagen():
    assert aantal_deze_keer(ALLEEN_DEZE_KEER, 40, 100) == (40, None)


def test_totaal_tot_nu_min_eerder_gemeld():
    assert aantal_deze_keer(TOTAAL_TOT_NU, 140, 100) == (40, None)


def test_nul_mag():
    assert aantal_deze_keer(ALLEEN_DEZE_KEER, 0, 0) == (0, None)
    assert aantal_deze_keer(TOTAAL_TOT_NU, 100, 100) == (0, None)


def test_leeg_is_verplicht():
    aantal, fout = aantal_deze_keer(ALLEEN_DEZE_KEER, None, 0)
    assert aantal is None and fout


def test_totaal_lager_dan_eerder_geeft_fout():
    aantal, fout = aantal_deze_keer(TOTAAL_TOT_NU, 80, 100)
    assert aantal is None and "lager" in fout


def test_gemaakt_telt_runs_op_en_slaat_lege_over():
    runs = [
        {"productieordernr": "100", "bewerkingsplaats": "DR004", "aantal_gemaakt": 60},
        {"productieordernr": "100/001", "bewerkingsplaats": "dr004", "aantal_gemaakt": 40.0},
        {"productieordernr": "100", "bewerkingsplaats": "DR004", "aantal_gemaakt": None},
        {"productieordernr": "101", "bewerkingsplaats": "DR004", "aantal_gemaakt": float("nan")},
    ]
    assert gemaakt_per_bewerking(runs) == {("100", "DR004"): 100}


def test_gestopt_tekst():
    assert gestopt_tekst(120, 500) == f"{GESTOPT} 120/500"
    assert gestopt_tekst(120, None) == f"{GESTOPT} 120"
    assert gestopt_tekst(None, 500) == GESTOPT


def _run(nr, order, plaats, start, stop, aantal):
    return {
        "id": nr, "productieordernr": order, "bewerkingsplaats": plaats,
        "machine": plaats, "gestart_op": start, "gestopt_op": stop, "aantal_gemaakt": aantal,
    }


def _planning(monkeypatch, starts):
    regels = [
        {"productienummer": "100", "plaats": "DR004", "artikel": "A1", "week": "2026-49",
         "uren": 5, "seriegrootte": 500},
        {"productienummer": "100", "plaats": "FR003", "artikel": "A1", "week": "2026-50",
         "uren": 2, "seriegrootte": 500},
        {"productienummer": "101", "plaats": "DR004", "artikel": "B2", "week": "2026-49",
         "uren": 3, "seriegrootte": 200},
    ]
    monkeypatch.setattr(status, "laad_gegevens", lambda naam: (regels, None))
    monkeypatch.setattr(status, "_stilstanden", lambda: [])
    tabellen = {"order_starts": starts}
    monkeypatch.setattr(status, "_haal_tabel", lambda naam: pd.DataFrame(tabellen.get(naam, [])))
    return status.status_per_bewerking()


def test_planning_toont_gestopt_met_aantal(monkeypatch):
    planning = _planning(monkeypatch, [
        _run(1, "100", "DR004", "2026-12-01T08:00:00+00:00", "2026-12-01T12:00:00+00:00", 70),
        _run(2, "100", "DR004", "2026-12-02T08:00:00+00:00", "2026-12-02T12:00:00+00:00", 50),
        _run(3, "101", "DR004", "2026-12-02T08:00:00+00:00", None, None),
    ])
    tekst = dict(zip(zip(planning["productienummer"], planning["plaats"]), planning["app_status_tekst"]))
    assert tekst[("100", "DR004")] == f"{GESTOPT} 120/500"
    # app_status zelf blijft gewoon Gestopt (voor tellen en filteren)
    assert set(planning[planning["plaats"] == "DR004"]["app_status"]) == {GESTOPT, status.IN_PRODUCTIE}
    assert tekst[("101", "DR004")] == status.IN_PRODUCTIE


def test_oude_stop_zonder_aantal_blijft_gewoon_gestopt(monkeypatch):
    planning = _planning(monkeypatch, [
        _run(1, "100", "DR004", "2026-12-01T08:00:00+00:00", "2026-12-01T12:00:00+00:00", None),
    ])
    rij = planning[(planning["productienummer"] == "100") & (planning["plaats"] == "DR004")].iloc[0]
    assert rij["app_status_tekst"] == GESTOPT


def test_voorraad_per_artikel_met_aantal_en_meer_gestopte_bewerkingen(monkeypatch):
    planning = _planning(monkeypatch, [
        _run(1, "100", "DR004", "2026-12-01T08:00:00+00:00", "2026-12-01T12:00:00+00:00", 120),
        _run(2, "100", "FR003", "2026-12-02T08:00:00+00:00", "2026-12-02T12:00:00+00:00", 30),
    ])
    uitkomst = status.status_tekst_per_artikel(planning)
    assert uitkomst["A1"] in {f"{GESTOPT} 120/500 +1", f"{GESTOPT} 30/500 +1"}
    assert uitkomst["B2"] == status.GEPLAND


# ---------- Velden bij het stoppen (components/order_actie.py) ----------

def test_aantal_wordt_meegestuurd():
    gegevens = stop_gegevens("nu", False, None, 25)
    assert gegevens["aantal_gemaakt"] == 25
    assert gegevens["onbemand_uren"] is None


def test_leeg_aantal_wordt_niet_meegestuurd():
    # Bij Ja (gereed) gaat er geen aantal mee; dat vult de operator in de afkeur-pop-up in
    assert "aantal_gemaakt" not in stop_gegevens("nu", True, 6.5, None)
