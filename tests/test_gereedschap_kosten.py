# Gereedschapskosten per order (utils/gereedschap_kosten.py) met verzonnen voorbeeldcijfers.
from utils.gereedschap_kosten import kosten_per_order, kosten_per_stuk, prijzen_van

PRIJZEN = prijzen_van([{"code": "A", "prijs": 10}, {"code": "B", "prijs": "2.5"}, {"code": "X"}])


def test_prijzen_van_slaat_kapotte_regels_over():
    assert PRIJZEN == {"A": 10.0, "B": 2.5}


def test_kosten_per_order_telt_aantal_keer_prijs():
    boekingen = [
        {"ordernummer": "100", "code": "A", "aantal": 2},
        {"ordernummer": "100", "code": "B", "aantal": 4},
        {"ordernummer": "200", "code": "A", "aantal": 1},
    ]
    uit = kosten_per_order(boekingen, PRIJZEN)
    assert uit["100"]["kosten"] == 30.0
    assert uit["100"]["stuks"] == 6
    assert uit["100"]["boekingen"] == 2
    assert uit["200"]["kosten"] == 10.0


def test_gereedschap_zonder_prijs_wordt_gemeld_en_telt_niet_mee():
    uit = kosten_per_order([{"ordernummer": "100", "code": "Z", "aantal": 3}], PRIJZEN)
    assert uit["100"]["kosten"] == 0.0
    assert uit["100"]["zonder_prijs"] == {"Z"}


def test_lege_ordernummers_en_geen_boekingen():
    assert kosten_per_order([], PRIJZEN) == {}
    assert kosten_per_order([{"ordernummer": " ", "code": "A", "aantal": 1}], PRIJZEN) == {}


def test_kosten_per_stuk():
    assert kosten_per_stuk(30.0, 60) == 0.5
    assert kosten_per_stuk(30.0, 0) is None
    assert kosten_per_stuk(30.0, None) is None
