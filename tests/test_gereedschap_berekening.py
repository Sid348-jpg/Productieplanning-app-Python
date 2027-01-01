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


def _t(soort, bewerking="Draaien", **velden):
    return dict(bewerking=bewerking, soort_bewerking=soort, **velden)


def test_rekenwijze_per_soort():
    assert bk.rekenwijze({"bewerking": "Draaien"}) == "draaien"          # oude test zonder soort
    assert bk.rekenwijze(_t("Nadraaien")) == "draaien"
    assert bk.rekenwijze(_t("Boren", "Frezen")) == "boren"
    assert bk.rekenwijze(_t("Voorfrezen", "Frezen")) == "frezen"
    assert bk.rekenwijze(_t("Afwikkelen", "Vertanden")) == "vertanden"
    assert bk.rekenwijze({"bewerking": "Vertanden"}) == "vertanden"
    for bewerking, soorten in bk.SOORTEN.items():
        for soort in soorten:
            assert bk.rekenwijze(_t(soort, bewerking))  # elke soort heeft een rekenwijze


def test_insteken():
    # Insteekdiepte 3 mm, steekbreedte 4 mm; n = 150000 / (pi x 40) = 1193,7
    t = _t("Insteken", vc=150, voeding_f=0.05, diameter=40, snedediepte_ap=3, snedebreedte_ae=4)
    n = 150000 / (math.pi * 40)
    assert bk.bewerkingstijd_sec(t) == pytest.approx(3 / (0.05 * n) * 60)   # 3,0 sec
    assert bk.spaanvolume_q(t) == pytest.approx(150 * 0.05 * 4)             # 30
    assert bk.volume_per_stuk(t) is None


def test_afsteken():
    t = _t("Afsteken", vc=120, voeding_f=0.08, diameter=50, snedebreedte_ae=3)
    n = 120000 / (math.pi * 50)
    assert bk.bewerkingstijd_sec(t) == pytest.approx(25 / (0.08 * n) * 60)  # 24,5 sec
    assert bk.spaanvolume_q(t) == pytest.approx(28.8)


def test_draadsnijden_en_tappen():
    t = _t("Draadsnijden", vc=100, diameter=30, spoed=1.5, aantal_snedes=8, snijlengte=20)
    n = 100000 / (math.pi * 30)
    assert bk.bewerkingstijd_sec(t) == pytest.approx(8 * 20 / (1.5 * n) * 60)   # 6,0 sec
    assert bk.bewerkingstijd_sec(dict(t, aantal_snedes=None)) is None
    assert bk.spaanvolume_q(t) is None
    tap = _t("Tappen", "Frezen", vc=10, diameter=8, spoed=1.25, snijlengte=16)
    n = 10000 / (math.pi * 8)
    assert bk.bewerkingstijd_sec(tap) == pytest.approx(2 * 16 / (1.25 * n) * 60)  # 3,9 sec


def test_boren_en_ruimen():
    boor = _t("Boren", vc=80, voeding_f=0.2, diameter=10, snijlengte=30)
    n = 80000 / (math.pi * 10)
    assert bk.bewerkingstijd_sec(boor) == pytest.approx(30 / (0.2 * n) * 60)    # 3,5 sec
    assert bk.spaanvolume_q(boor) == pytest.approx(10 * 0.2 * 80 / 4)           # 40
    ruim = dict(boor, soort_bewerking="Ruimen")
    assert bk.bewerkingstijd_sec(ruim) == pytest.approx(bk.bewerkingstijd_sec(boor))
    assert bk.spaanvolume_q(ruim) is None


def test_draadfrezen_en_spiebaan():
    df = _t("Draadfrezen", "Frezen", vc=100, voeding_fz=0.05, aantal_tanden=3,
            diameter=10, snijlengte=60)
    vf = 0.05 * 3 * 100000 / (math.pi * 10)
    assert bk.bewerkingstijd_sec(df) == pytest.approx(60 / vf * 60)
    assert bk.spaanvolume_q(df) is None
    spie = _t("Spiebaansteken", snijlengte=40, snedebreedte_ae=8, snedediepte_ap=4)
    assert bk.bewerkingstijd_sec(spie) is None and bk.spaanvolume_q(spie) is None


def test_snedes_draaien():
    # D 60 -> snede 1 ap 2 (L 100) op D 60, snede 2 ap 1 (L 80) op D 56
    t = dict(DRAAIEN, snedediepte_ap=None, snijlengte=None,
             snedes=[{"lengte": 100, "ap": 2}, {"lengte": 80, "ap": 1}, {"lengte": None, "ap": 1}])
    n1, n2 = 220000 / (math.pi * 60), 220000 / (math.pi * 56)
    regels = bk.snedes_overzicht(t)
    assert [r["diameter"] for r in regels] == [60, 56]        # onvolledige regel telt niet
    tijd = 100 / (0.25 * n1) * 60 + 80 / (0.25 * n2) * 60
    assert bk.bewerkingstijd_sec(t) == pytest.approx(tijd)
    volume = math.pi * 60 * 2 * 100 / 1000 + math.pi * 56 * 1 * 80 / 1000
    assert bk.volume_per_stuk(t) == pytest.approx(volume)
    assert bk.spaanvolume_q(t) == pytest.approx(volume / (tijd / 60))
    # Eén snede geeft hetzelfde als de gewone velden
    een = dict(DRAAIEN, snedes=[{"lengte": 100, "ap": 2}])
    assert bk.bewerkingstijd_sec(een) == pytest.approx(bk.bewerkingstijd_sec(DRAAIEN))
    assert bk.spaanvolume_q(een) == pytest.approx(bk.spaanvolume_q(DRAAIEN))


def test_snedes_frezen_en_niet_bij_boren():
    t = dict(FREZEN, snedes=[{"lengte": 200, "ap": 3}, {"lengte": 200, "ap": 1}])
    vf = 0.1 * 4 * 180000 / (math.pi * 16)
    assert bk.bewerkingstijd_sec(t) == pytest.approx(400 / vf * 60)
    assert bk.spaanvolume_q(t) == pytest.approx((3 * 8 * 200 + 1 * 8 * 200) / 1000 / (400 / vf))
    boor = dict(bewerking="Draaien", soort_bewerking="Boren", vc=80, voeding_f=0.2,
                diameter=10, snijlengte=30, snedes=[{"lengte": 999, "ap": 1}])
    assert bk.bewerkingstijd_sec(boor) == pytest.approx(30 / (0.2 * 80000 / (math.pi * 10)) * 60)


def test_spiebaansteken():
    # Max diepte 4 mm, ingaand 500 omw/min (2:1 houder = 1000 slagen/min),
    # voeding 0,04 mm/omw: tijd = 4 / (0,04 x 500) = 0,2 min = 12 sec,
    # 200 slagen, 0,02 mm per slag
    t = _t("Spiebaansteken", snedediepte_ap=4, toerental=500, voeding_f=0.04)
    info = bk.spiebaan_overzicht(t)
    assert info["slaglengte"] == 32
    assert info["slagen_per_min"] == pytest.approx(1000)
    assert info["aantal_slagen"] == pytest.approx(200)
    assert info["diepte_per_slag"] == pytest.approx(0.02)
    assert bk.bewerkingstijd_sec(t) == pytest.approx(12)
    assert bk.spaanvolume_q(t) is None
    # Zonder voeding: alleen slagen per minuut
    zonder = bk.spiebaan_overzicht(_t("Spiebaansteken", snedediepte_ap=4, toerental=500))
    assert zonder["slagen_per_min"] == 1000 and zonder["tijd"] is None


def test_vertanden():
    # vc 100, D 63,66 -> n = 500; vf = 0,1 x 10 x 500 = 500 mm/min; L 50 -> 6 sec
    for soort in ("Schijffrezen", "Afwikkelen"):
        t = _t(soort, "Vertanden", vc=100, voeding_fz=0.1, aantal_tanden=10,
               diameter=100000 / (math.pi * 500), snijlengte=50, snedediepte_ap=2.25)
        assert bk.bewerkingstijd_sec(t) == pytest.approx(6)
        assert bk.spaanvolume_q(t) is None


def test_vertanden_label_l_per_product():
    from utils import gereedschap_keuzes as kz
    labels = {p: dict((v, l) for v, l, _, _ in kz.velden_voor(
        _t("Afwikkelen", "Vertanden", vertand_product=p)))["snijlengte"]
        for p in (None, "Tandwiel", "Worm", "Wormwiel")}
    assert labels == {None: "L (mm)", "Tandwiel": "Productdikte L (mm)",
                      "Worm": "Vertandlengte L (mm)",
                      "Wormwiel": "Radiale inloopafstand L (mm)"}


def test_snedes_frezen_met_eigen_snedebreedte():
    # 3 snedes met eigen ae (verzonnen getallen): 4,8 + 4,8 + 1,8 = 11,4 cm3
    t = dict(FREZEN, snedebreedte_ae=None, snedes=[
        {"lengte": 200, "ap": 3, "ae": 8}, {"lengte": 200, "ap": 3, "ae": 8},
        {"lengte": 150, "ap": 3, "ae": 4}])
    vf = 0.1 * 4 * 180000 / (math.pi * 16)
    assert bk.bewerkingstijd_sec(t) == pytest.approx(550 / vf * 60)
    assert bk.volume_per_stuk(t) == pytest.approx(11.4)
    assert bk.spaanvolume_q(t) == pytest.approx(11.4 / (550 / vf))
    # Zonder ae: tijd wel, volume niet
    leeg = dict(t, snedes=[{"lengte": 200, "ap": 3}])
    assert bk.bewerkingstijd_sec(leeg) is not None and bk.volume_per_stuk(leeg) is None


def test_kosten_wisselplaten_en_freesbody():
    t = dict(FREZEN, prijs=12, aantal_snijkanten=4, standtijd=100, aantal_wisselplaten=4,
             prijs_freesbody=350, levensduur_freesbody=5000, seriegrootte=500)
    assert bk.platen_per_stuk(t) == pytest.approx(0.12)
    assert bk.body_per_stuk(t) == pytest.approx(0.07)
    assert bk.kosten_per_stuk(t) == pytest.approx(0.19)
    assert bk.kosten_per_serie(t) == pytest.approx(95)
    # Zonder levensduur telt de body niet mee; zonder aantal platen telt er 1
    assert bk.kosten_per_stuk(dict(t, levensduur_freesbody=None)) == pytest.approx(0.12)
    assert bk.kosten_per_stuk(dict(t, prijs_freesbody=None, aantal_wisselplaten=None)) == pytest.approx(0.03)
    # Alleen bij frezen
    assert bk.kosten_per_stuk(dict(t, bewerking="Draaien")) == pytest.approx(0.03)
