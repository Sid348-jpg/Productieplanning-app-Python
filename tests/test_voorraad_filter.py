import pandas as pd

from utils.voorraad_filter import FILTERS, filter_voorraad


def _tabel():
    # Verzonnen voorbeeldgegevens
    return pd.DataFrame(
        {
            "artikelnummer": ["A", "B", "C", "D", "E"],
            "status": ["🟣 Gepland", "🟢 In productie", "🟠 Gestopt", "", "🔴 Storing"],
            "voorraad": [10, 5, 0, 3, 8],
            "minimum": [5, 10, 1, 0, 0],
            "beschikbaar": [10, -2, 0, 3, 8],
        }
    )


def _nummers(keuze):
    return list(filter_voorraad(_tabel(), keuze)["artikelnummer"])


def test_alle_artikelen():
    assert _nummers("Alle artikelen") == ["A", "B", "C", "D", "E"]


def test_in_de_planning():
    assert _nummers("Alleen artikelen in de planning") == ["A", "B", "C", "E"]


def test_gepland():
    assert _nummers("Gepland") == ["A"]


def test_gepland_en_in_productie():
    assert _nummers("Gepland en in productie") == ["A", "B"]


def test_gestopt():
    assert _nummers("Gestopt") == ["C"]


def test_onder_minimum_en_te_veel_gereserveerd():
    assert _nummers("Voorraad onder minimum") == ["B", "C"]
    assert _nummers("Meer gereserveerd dan voorraad") == ["B"]


def test_elke_keuze_werkt():
    for keuze in FILTERS:
        filter_voorraad(_tabel(), keuze)
