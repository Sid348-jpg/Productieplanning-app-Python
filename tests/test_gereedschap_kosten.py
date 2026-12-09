# Gereedschapskosten per order uit de benchmarks (utils/gereedschap_kosten.py), verzonnen voorbeeldcijfers.
import pytest

from utils.gereedschap_kosten import (
    benchmarks_per_artikel,
    gereed_van,
    kosten_per,
    kosten_per_order,
)


def _bm(artikel, kosten_per_stuk, bewerking="Draaien", soort="Voordraaien", machine="", benchmark=True):
    # prijs / snijkanten / stuks per snijkant = kosten per stuk (1 snijkant, 1 stuk per snijkant)
    test = {"artikelnummer": artikel, "is_benchmark": benchmark, "bewerking": bewerking,
            "soort_bewerking": soort, "bewerkingsplaats": machine, "aantal_snijkanten": 1}
    if kosten_per_stuk is not None:
        test.update(prijs=kosten_per_stuk, standtijd_eenheid="stuks", standtijd=1)
    return test


def _order(nummer, artikel, gereed, besteld=100):
    return {"ordernummer": nummer, "artikelnummer": artikel, "omschrijving": "Voorbeeld",
            "productiestatus": f"{gereed} van {besteld} gereed"}


TESTS = [
    _bm("F.1000", 2.0),
    _bm("f.1000 ", 0.5, bewerking="Frezen", soort="Voorfrezen"),  # zelfde artikel, andere schrijfwijze
    _bm("F.1000", 9.0, benchmark=False),  # geen benchmark: telt niet
    _bm("F.2000", None),  # benchmark zonder prijs
]


def test_benchmarks_per_artikel_alleen_benchmarks():
    per = benchmarks_per_artikel(TESTS)
    assert len(per["F.1000"]) == 2
    assert len(per["F.2000"]) == 1


def test_gereed_van():
    assert gereed_van({"productiestatus": "5 van 20 gereed"}) == 5
    assert gereed_van({"productiestatus": ""}) is None


def test_kosten_per_order_som_benchmarks_maal_gereed():
    uit = {r["order"]: r for r in kosten_per_order(
        [_order("100", "F.1000", 10), _order("200", "F.2000", 4), _order("300", "F.3000", 7)], TESTS)}
    assert uit["100"]["per_stuk"] == pytest.approx(2.5)
    assert uit["100"]["kosten"] == pytest.approx(25.0)
    assert uit["100"]["benchmarks"] == 2
    # benchmark zonder kosten per stuk: gemeld, geen kosten
    assert uit["200"]["kosten"] is None and uit["200"]["onvolledig"] == ["Draaien · Voordraaien"]
    # geen benchmark
    assert uit["300"]["benchmarks"] == 0 and uit["300"]["kosten"] is None


def test_nog_niets_gereed_geeft_nul():
    uit = kosten_per_order([_order("100", "F.1000", 0)], TESTS)
    assert uit[0]["kosten"] == 0


def test_kosten_per_bewerking_en_artikel():
    orders = [_order("100", "F.1000", 10), _order("101", "F.1000", 2)]
    per = kosten_per(orders, TESTS, "Bewerking")
    assert per["Draaien · Voordraaien"]["kosten"] == pytest.approx(24.0)
    assert per["Frezen · Voorfrezen"]["kosten"] == pytest.approx(6.0)
    per = kosten_per(orders, TESTS, "Artikel")
    assert per["F.1000"]["kosten"] == pytest.approx(30.0)
    assert per["F.1000"]["orders"] == 2 and per["F.1000"]["stuks"] == 12


def test_machinegroep_uit_bewerking_als_machine_ontbreekt():
    per = kosten_per([_order("100", "F.1000", 1)], TESTS, "Machinegroep")
    assert set(per) == {"A - Draaien", "C - Frezen"}


def test_een_benchmark_per_soort_de_nieuwste_telt():
    from utils.gereedschap_kosten import andere_benchmarks
    oud = dict(_bm("F.5000", 3.0), id=1, datum="2026-01-01")
    nieuw = dict(_bm("F.5000", 1.0), id=2, datum="2026-06-01")
    ander = dict(_bm("F.5000", 0.5, soort="Nadraaien"), id=3)
    per = benchmarks_per_artikel([oud, nieuw, ander])
    assert sorted(t["id"] for t in per["F.5000"]) == [2, 3]
    assert [t["id"] for t in andere_benchmarks([oud, nieuw, ander], nieuw)] == [1]
    # oude test zonder soort telt als Voordraaien
    zonder_soort = dict(_bm("F.5000", 2.0, soort=None), id=4)
    assert [t["id"] for t in andere_benchmarks([oud, zonder_soort], zonder_soort)] == [1]


def test_afgeronde_orders_tellen_mee():
    from utils.gereedschap_kosten import AFGEROND, OPEN, alle_orders
    orders = alle_orders(
        [_order("100", "F.1000", 10)],
        [{"productienummer": "100", "artikelnummer": "F.1000", "geproduceerd": 99},  # ook open: open telt
         {"productienummer": "900", "artikelnummer": "F.1000", "omschrijving": "Oud",
          "geproduceerd": 40, "productie_gereed": "2026-03-04T00:00:00"}],
    )
    uit = {r["order"]: r for r in kosten_per_order(orders, TESTS)}
    assert uit["100"]["status"] == OPEN and uit["100"]["gereed"] == 10
    assert uit["900"]["status"] == AFGEROND and uit["900"]["gereed_op"] == "2026-03-04"
    assert uit["900"]["kosten"] == pytest.approx(100.0)  # 2,5 per stuk x 40
