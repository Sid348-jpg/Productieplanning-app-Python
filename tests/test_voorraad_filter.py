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


# ---------------- Testfilters ----------------
from utils.voorraad_filter import TEST_FILTERS, filter_test  # noqa: E402


def _test_tabel():
    # Verzonnen voorbeeldgegevens
    return pd.DataFrame(
        {
            "artikelnummer": ["A", "B", "C", "D", "E", "F"],
            "status": ["", "🟣 Gepland", "", "🟢 In productie", "", ""],
            "voorraad": [10, 2, 0, 12, 14, 5],
            "minimum": [0, 5, 0, 10, 10, 0],
            "beschikbaar": [10, -3, 0, 12, 14, -1],
        }
    )


def _test_nummers(keuze, gemaakt=None):
    return list(filter_test(_test_tabel(), keuze, gemaakt)["artikelnummer"])


def test_direct_leverbaar():
    assert _test_nummers("Direct leverbaar") == ["A", "D", "E"]


def test_niet_leverbaar_en_niet_gepland():
    assert _test_nummers("Niet leverbaar en niet gepland") == ["C", "F"]


def test_tekort_maar_al_gepland():
    assert _test_nummers("Tekort maar al gepland") == ["B"]


def test_bijna_onder_minimum():
    # D: 12 en E: 14 liggen tussen 10 en 15; B zit al onder het minimum
    assert _test_nummers("Bijna onder minimum") == ["D", "E"]


def test_geen_voorraad():
    assert _test_nummers("Geen voorraad") == ["C"]


def test_voorraad_zonder_beweging():
    assert _test_nummers("Voorraad zonder beweging", {"A", "E"}) == ["B", "D", "F"]


def test_geen_testfilter_en_samen_met_gewoon_filter():
    assert _test_nummers("Geen testfilter") == ["A", "B", "C", "D", "E", "F"]
    for keuze in TEST_FILTERS:
        filter_test(_test_tabel(), keuze, set())
    # Samen: in de planning + direct leverbaar
    samen = filter_test(filter_voorraad(_test_tabel(), "Alleen artikelen in de planning"), "Direct leverbaar")
    assert list(samen["artikelnummer"]) == ["D"]


def test_uitbesteed_filters():
    from utils.uitbesteding import open_per_order, uitbesteed_per_artikel

    per_order = open_per_order([
        {"productienummer": "100/001", "besteld_ja": True},   # artikel A ligt bij de leverancier
        {"productienummer": "200", "besteld_ja": False},      # artikel B nog niet besteld
    ])
    orders = [
        {"ordernummer": "100", "artikelnummer": "A"},
        {"ordernummer": "200", "artikelnummer": "B"},
        {"ordernummer": "300", "artikelnummer": "C"},
    ]
    uitbesteed = uitbesteed_per_artikel(orders, per_order)
    kies = lambda k: list(filter_voorraad(_tabel(), k, uitbesteed)["artikelnummer"])
    assert kies("Uitbesteed (alles)") == ["A", "B"]
    assert kies("Uitbesteed: ligt bij leverancier") == ["A"]
    assert kies("Uitbesteed: nog niet besteld") == ["B"]
    assert list(filter_voorraad(_tabel(), "Uitbesteed (alles)")["artikelnummer"]) == []  # nog niets opgehaald
