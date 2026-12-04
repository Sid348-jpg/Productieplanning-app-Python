# Tests voor de filters en tabelregels van het Overzicht (utils/gereedschap_overzicht.py).
from utils import gereedschap_overzicht as ov

BASIS = {"voeding_f": 0.25, "snedediepte_ap": 2, "diameter": 60, "snijlengte": 100,
         "aantal_snijkanten": 4, "gereedschap_type": "Wisselplaat"}
TESTS = [
    dict(BASIS, id=1, bewerking="Draaien", leverancier="Sandvik", artikelnummer="A1",
         operator="Jan", vc=220, standtijd=120, prijs=12, is_benchmark=True),
    dict(BASIS, id=2, bewerking="Draaien", leverancier="Iscar", artikelnummer="A1",
         operator="Piet", vc=250, standtijd=150, prijs=15, benchmark_id=1),
    dict(BASIS, id=3, bewerking="Frezen", leverancier="Walter", artikelnummer="B2",
         operator="Jan", gereedschap_type="VHM frees"),
]


def _ids(tests):
    return [t["id"] for t in tests]


def test_geen_filter_geeft_alles():
    assert _ids(ov.filter_tests(TESTS, {})) == [1, 2, 3]
    assert _ids(ov.filter_tests(TESTS, {"leverancier": []})) == [1, 2, 3]


def test_filters_combineren():
    assert _ids(ov.filter_tests(TESTS, {"operator": ["Jan"]})) == [1, 3]
    assert _ids(ov.filter_tests(TESTS, {"operator": ["Jan"], "bewerking": ["Draaien"]})) == [1]
    assert _ids(ov.filter_tests(TESTS, {"leverancier": ["Iscar", "Walter"]})) == [2, 3]
    assert _ids(ov.filter_tests(TESTS, {"gereedschap_type": ["VHM frees"]})) == [3]
    assert ov.filter_tests(TESTS, {"artikelnummer": ["X"]}) == []


def test_filter_opties():
    assert ov.filter_opties(TESTS, "operator") == ["Jan", "Piet"]
    assert ov.filter_opties(TESTS, "artikelnummer") == ["A1", "B2"]


def test_score_ook_als_benchmark_weggefilterd_is():
    # Alleen Iscar zichtbaar; de benchmark (Sandvik) is weggefilterd
    zichtbaar = ov.filter_tests(TESTS, {"leverancier": ["Iscar"]})
    [regel] = ov.tabel_regels(zichtbaar, TESTS)
    assert round(regel["score_standtijd"]) == 25
    assert round(regel["score_tijd"]) == -12
    assert regel["vergeleken_met"].startswith("Sandvik")


def test_tabelregels_zonder_benchmark():
    regels = {r["id"]: r for r in ov.tabel_regels(TESTS, TESTS)}
    assert regels[1]["benchmark"] == "✓"
    assert regels[3]["benchmark"] == ""
    assert regels[3]["score_kosten"] is None
    assert regels[3]["gereedschap"] == "VHM frees"  # geen code: type


def test_dashboard_cijfers():
    import datetime as dt
    bm = {"id": 1, "bewerking": "Draaien", "leverancier": "Sandvik", "datum": "2026-11-30",
          "standtijd": 100, "prijs": 10, "is_benchmark": True}
    goedkoper = {"id": 2, "bewerking": "Draaien", "leverancier": "Iscar", "datum": "2026-12-01",
                 "standtijd": 125, "prijs": 10, "benchmark_id": 1}     # -20% kosten/stuk
    duurder = {"id": 3, "bewerking": "Draaien", "leverancier": "Walter", "datum": "2026-12-02",
               "standtijd": 80, "prijs": 10, "benchmark_id": 1}
    vandaag = dt.date(2026, 12, 3)
    assert ov.dashboard_cijfers([bm, goedkoper, duurder], vandaag) == (
        2, 3, "Beste: Iscar -20% kosten/stuk")
    assert ov.dashboard_cijfers([bm, duurder], vandaag) == (
        1, 2, "Nog geen test goedkoper dan de benchmark")
    assert ov.dashboard_cijfers([], vandaag) == (0, 0, "Nog geen test goedkoper dan de benchmark")
