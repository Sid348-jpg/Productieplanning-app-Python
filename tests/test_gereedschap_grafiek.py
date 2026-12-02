# Tests voor de gegevens van de grafiek (utils/gereedschap_grafiek.py).
from utils import gereedschap_grafiek as gr

BASIS = {"bewerking": "Draaien", "voeding_f": 0.25, "snedediepte_ap": 2, "diameter": 60,
         "snijlengte": 100, "aantal_snijkanten": 4, "gereedschap_type": "Wisselplaat"}
BM = dict(BASIS, id=1, leverancier="Sandvik", datum="2026-11-30", vc=220,
          standtijd=120, prijs=12, is_benchmark=True)
ISCAR = dict(BASIS, id=2, leverancier="Iscar", datum="2026-12-01", vc=250,
             standtijd=150, prijs=15, benchmark_id=1)
WALTER = dict(BASIS, id=3, leverancier="Walter", datum="2026-12-02", vc=200,
              standtijd=100, prijs=13, benchmark_id=1)
LOS = dict(BASIS, id=4, leverancier="Kennametal", vc=200, standtijd=90, prijs=9)
TESTS = [BM, ISCAR, WALTER, LOS]


def _per(regels, meting):
    return {r["naam"]: r for r in regels if r["meting"] == meting}


def test_alleen_tests_van_deze_benchmark():
    assert [t["id"] for t in gr.vergeleken_tests(TESTS, BM)] == [2, 3]
    namen = {r["naam"] for r in gr.grafiek_regels(TESTS, BM)}
    assert namen == {"Sandvik (30-11)", "Iscar (01-12)", "Walter (02-12)"}


def test_beter_en_slechter_per_meting():
    regels = gr.grafiek_regels(TESTS, BM)
    standtijd = _per(regels, "Standtijd (stuks per snijkant)")
    assert standtijd["Sandvik (30-11)"]["status"] == gr.BENCHMARK
    assert standtijd["Sandvik (30-11)"]["volgorde"] == 0          # bovenaan
    assert standtijd["Iscar (01-12)"]["label"] == "+25% beter"    # 150 vs 120
    assert standtijd["Walter (02-12)"]["label"] == "-17% slechter"
    kosten = _per(regels, "Kosten per stuk (€)")
    assert kosten["Iscar (01-12)"]["status"] == gr.GELIJK          # 0,025 = 0,025
    assert kosten["Iscar (01-12)"]["label"] == "+0%"
    assert kosten["Walter (02-12)"]["status"] == gr.SLECHTER       # 0,0325: duurder
    assert kosten["Walter (02-12)"]["tekst"] == "€ 0,033"
    tijd = _per(regels, "Bewerkingstijd (sec)")
    assert tijd["Iscar (01-12)"]["label"] == "-12% beter"          # sneller
    assert tijd["Walter (02-12)"]["label"] == "+10% slechter"      # langzamer


def test_ontbrekende_waarde_wordt_overgeslagen():
    zonder_prijs = dict(ISCAR, id=5, prijs=None)
    regels = gr.grafiek_regels([BM, zonder_prijs], BM)
    kosten = _per(regels, "Kosten per stuk (€)")
    assert len(kosten) == 1                                        # alleen de benchmark
    assert len(_per(regels, "Bewerkingstijd (sec)")) == 2


def test_dubbele_namen_worden_uniek():
    tweede = dict(ISCAR, id=9)
    namen = [r["naam"] for r in gr.grafiek_regels([BM, ISCAR, tweede], BM)
             if r["meting"] == "Bewerkingstijd (sec)"]
    assert namen == ["Sandvik (30-11)", "Iscar (01-12)", "Iscar (01-12) #9"]
