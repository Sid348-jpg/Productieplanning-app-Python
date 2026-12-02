# Tests voor de rekenregels van Gereedschap testen (utils/gereedschap_berekening.py).
# De verwachte waarden zijn met de hand nagerekend.
import math

import pytest

from utils import gereedschap_berekening as bk

DRAAIEN = {
    "bewerking": "Draaien", "vc": 220, "voeding_f": 0.25,
    "snedediepte_ap": 2, "diameter": 60, "snijlengte": 100,
    "standtijd": 120, "prijs": 12, "aantal_snijkanten": 4,
}
FREZEN = {
    "bewerking": "Frezen", "vc": 180, "voeding_fz": 0.1,
    "aantal_tanden": 4, "diameter": 16, "snedediepte_ap": 3,
    "snedebreedte_ae": 8, "snijlengte": 200,
    "standtijd": 300, "prijs": 85,
}


def test_getal():
    assert bk.getal("0,25") == 0.25
    assert bk.getal("") is None
    assert bk.getal(None) is None
    assert bk.getal("abc") is None
    assert bk.getal(3) == 3.0


def test_toerental():
    # n = vc x 1000 / (pi x D)
    assert bk.toerental(220, 60) == pytest.approx(220000 / (math.pi * 60))
    assert bk.toerental(220, 0) is None
    assert bk.toerental(None, 60) is None


def test_draaien():
    n = 220000 / (math.pi * 60)                       # 1167,1 omw/min
    assert bk.bewerkingstijd_sec(DRAAIEN) == pytest.approx(100 / (0.25 * n) * 60)  # 20,6 sec
    assert bk.spaanvolume_q(DRAAIEN) == pytest.approx(110)                         # 220 x 0,25 x 2
    assert bk.volume_per_stuk(DRAAIEN) == pytest.approx(math.pi * 60 * 2 * 100 / 1000)  # 37,7
    assert bk.totaal_volume(DRAAIEN) == pytest.approx(120 * math.pi * 60 * 2 * 100 / 1000)
    assert bk.kosten_per_stuk(DRAAIEN) == pytest.approx(12 / 4 / 120)              # 0,025


def test_frezen():
    vf = 0.1 * 4 * 180000 / (math.pi * 16)            # 1432,4 mm/min
    assert bk.voedingssnelheid_frezen(180, 0.1, 4, 16) == pytest.approx(vf)
    assert bk.bewerkingstijd_sec(FREZEN) == pytest.approx(200 / vf * 60)           # 8,4 sec
    assert bk.spaanvolume_q(FREZEN) == pytest.approx(3 * 8 * vf / 1000)            # 34,4
    assert bk.volume_per_stuk(FREZEN) == pytest.approx(4.8)
    assert bk.totaal_volume(FREZEN) == pytest.approx(300 * 4.8)
    # Geen aantal snijkanten ingevuld: telt als 1
    assert bk.kosten_per_stuk(FREZEN) == pytest.approx(85 / 300)


def test_standtijd_in_minuten():
    test = dict(DRAAIEN, standtijd=30, standtijd_eenheid="minuten")
    tijd = bk.bewerkingstijd_sec(test)
    assert bk.stuks_per_snijkant(test) == pytest.approx(30 * 60 / tijd)
    # In minuten: totaal volume = Q x minuten, en dat komt overeen met stuks x volume per stuk
    assert bk.totaal_volume(test) == pytest.approx(110 * 30)
    assert bk.totaal_volume(test) == pytest.approx(
        bk.stuks_per_snijkant(test) * bk.volume_per_stuk(test))


def test_minuten_valt_terug_op_cyclustijd():
    test = {"bewerking": "Draaien", "standtijd": 10, "standtijd_eenheid": "minuten",
            "cyclustijd_sec": 30, "prijs": 6}
    assert bk.stuks_per_snijkant(test) == pytest.approx(20)
    assert bk.kosten_per_stuk(test) == pytest.approx(0.3)


def test_handmatig_volume_gaat_voor():
    assert bk.volume_per_stuk(dict(DRAAIEN, volume_per_stuk=50)) == 50


def test_ontbrekende_velden_geven_none():
    leeg = {"bewerking": "Draaien"}
    for functie in (bk.bewerkingstijd_sec, bk.spaanvolume_q, bk.volume_per_stuk,
                    bk.totaal_volume, bk.kosten_per_stuk, bk.stuks_per_snijkant):
        assert functie(leeg) is None


def test_vertanden_rekent_nog_niets_uit():
    test = {"bewerking": "Vertanden", "vc": 100, "voeding_f": 2, "snijlengte": 50}
    assert bk.bewerkingstijd_sec(test) is None
    assert bk.spaanvolume_q(test) is None
    assert bk.volume_per_stuk(dict(test, volume_per_stuk=12)) == 12


def test_verschil_procent():
    assert bk.verschil_procent(110, 100) == pytest.approx(10)
    assert bk.verschil_procent(80, 100) == pytest.approx(-20)
    assert bk.verschil_procent(80, 0) is None
    assert bk.verschil_procent(None, 100) is None


def test_score_ten_opzichte_van_benchmark():
    proef = dict(DRAAIEN, vc=250, standtijd=150, prijs=15)
    s = bk.score(proef, DRAAIEN)
    assert s["Standtijd"] == pytest.approx(25)        # 150 vs 120 stuks
    assert s["Kosten/stuk"] == pytest.approx(0)       # 0,025 vs 0,025
    assert s["Tijd"] == pytest.approx(220 / 250 * 100 - 100)  # -12%
    assert s["Q"] == pytest.approx(250 / 220 * 100 - 100)     # +14%
    assert bk.score(proef, None) == {"Standtijd": None, "Kosten/stuk": None,
                                     "Tijd": None, "Q": None}


def test_is_beter():
    assert bk.is_beter("Standtijd", 25) is True    # langer mee = beter
    assert bk.is_beter("Kosten/stuk", 10) is False  # duurder = slechter
    assert bk.is_beter("Tijd", -12) is True         # sneller = beter
    assert bk.is_beter("Q", -5) is False
    assert bk.is_beter("Tijd", 0.2) is None         # afgerond 0% = neutraal
    assert bk.is_beter("Q", None) is None


def test_prijs_per_serie():
    assert bk.kosten_per_serie(dict(DRAAIEN, seriegrootte=500)) == pytest.approx(12.5)
    assert bk.kosten_per_serie(DRAAIEN) is None               # geen seriegrootte
    # Verschil met benchmark bij de seriegrootte van de test:
    # proef 0,02/stuk (15/5/150) vs benchmark 0,025/stuk -> 500 x -0,005 = -2,50
    proef = dict(DRAAIEN, prijs=15, aantal_snijkanten=5, standtijd=150, seriegrootte=500)
    assert bk.verschil_per_serie(proef, DRAAIEN) == pytest.approx(-2.5)
    assert bk.verschil_per_serie(proef, None) is None
