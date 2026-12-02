from utils.opmaak import euro, getal_nl


def test_getal_nl():
    assert getal_nl(1234.5, 1) == "1.234,5"
    assert getal_nl(None) == "-"


def test_euro():
    assert euro(1234.5) == "€ 1.234,50"
    assert euro(-12) == "-€ 12,00"
    assert euro(None) == "-"
