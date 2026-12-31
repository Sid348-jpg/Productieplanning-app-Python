# Tests voor de nieuwe stijl van de pagina's onder Verspaning: kleuren, groepen en tellers
# (utils/kaart_stijl.py, utils/planning_kaarten.py, utils/orders_kaarten.py,
# utils/gereedschap_overzicht.py). Alleen verzonnen voorbeeldgegevens.
import datetime as dt

import pandas as pd

from utils import gereedschap_overzicht as ov
from utils import kaart_stijl as ks
from utils import orders_kaarten as ok
from utils import planning_kaarten as pk
from utils.status import GEREED, GESTOPT, IN_PRODUCTIE, ONDERHOUD, STORING


def test_getal_met_komma_en_punt():
    assert ks.getal(1234.5) == "1.234,5"
    assert ks.getal(3, 0) == "3"
    assert ks.getal(None) == "-"


def test_blokjes_tellen_per_10_procent():
    html = ks.blokjes(64, "#f00")
    assert html.count("#f00") == 6
    assert ks.blokjes(250, "#f00").count("#f00") == 10


def test_blokjes_per_20_procent_machinebenutting():
    # Machinebenutting: 5 blokjes van 20% (afgerond)
    assert ks.blokjes(64, "#f00", 5).count("#f00") == 3
    assert ks.blokjes(49, "#f00", 5).count("#f00") == 2
    assert ks.blokjes(250, "#f00", 5).count("#f00") == 5
    assert ks.blokjes(64, "#f00", 5).count("<span") == 5


def test_bezetting_kleur_zelfde_grenzen_als_voorheen():
    assert pk.bezetting_kleur(50) == ks.GROEN
    assert pk.bezetting_kleur(85) == ks.ORANJE
    assert pk.bezetting_kleur(100) == ks.ORANJE
    assert pk.bezetting_kleur(100.1) == ks.ROOD


def test_lamp_van_kaart_is_de_ergste_kleur():
    assert pk.zwaarste_kleur([ks.GROEN, ks.ORANJE]) == ks.ORANJE
    assert pk.zwaarste_kleur([ks.GROEN, ks.ROOD]) == ks.ROOD
    assert pk.zwaarste_kleur([]) == ks.GRIJS


def test_capaciteit_kaart_rood_bij_achterstand():
    weken = [("Wk 50 (nu)", 10, 20.0, False, True), ("Wk 51", 0, 0.0, False, False)]
    html = pk.capaciteit_kaart("A - Draaien", "draaien", 50, False, 4.0, weken)
    assert f"border-color:{ks.ROOD}" in html and "Achterstand 4,0 u" in html
    html = pk.capaciteit_kaart("A - Draaien", "draaien", 50, False, 0, weken)
    assert f"border-color:{ks.GROEN}" in html and "Geen achterstand" in html


def test_machine_lamp():
    assert pk.machine_lamp([GESTOPT, IN_PRODUCTIE]) == ks.GROEN
    assert pk.machine_lamp([IN_PRODUCTIE, STORING]) == ks.ROOD
    assert pk.machine_lamp([ONDERHOUD]) == pk.BLAUW
    assert pk.machine_lamp([GESTOPT]) == ks.DONKERBLAUW
    assert pk.machine_lamp([GESTOPT, IN_PRODUCTIE], melding=True) == ks.ORANJE
    assert pk.machine_lamp([STORING], melding=True) == ks.ROOD
    assert pk.machine_lamp(["", GEREED]) == ks.GRIJS


def test_order_tegel_gereed_zonder_prio_en_met_uren():
    regel = {"artikel": "VB-1", "productienr": "900001", "omschrijving": "As", "status": GEREED,
             "prio": "Prio 1", "overgeslagen": [], "start": "01-12-2026", "achterstand": 0}
    html = pk.order_tegel(regel, [("Wk 50 (nu)", 4.0), ("Wk 51", 0)], "Wk 50 (nu)")
    assert "gereed" in html and "Prio 1" not in html
    assert "Wk 50 · <b>4,0 u</b>" in html and "Wk 51" not in html


def test_lever_groep():
    vandaag = dt.date(2026, 12, 9)  # woensdag, week 50
    assert ok.lever_groep(pd.Timestamp("2026-12-08"), vandaag) == ok.VERSTREKEN
    assert ok.lever_groep(pd.Timestamp("2026-12-09"), vandaag) == ok.DEZE_WEEK
    assert ok.lever_groep(pd.Timestamp("2026-12-13"), vandaag) == ok.DEZE_WEEK  # zondag
    assert ok.lever_groep(pd.Timestamp("2026-12-14"), vandaag) == ok.LATER
    assert ok.lever_groep(pd.NaT, vandaag) == ok.LATER


def test_tellingen_over_alle_orders():
    tabel = pd.DataFrame({
        "leverdatum": pd.to_datetime(["2026-12-01", "2026-12-20", None]),
        "planstatus": [IN_PRODUCTIE, "", GESTOPT],
    })
    t = ok.tellingen(tabel, dt.date(2026, 12, 9))
    assert t == {"open": 3, "verstreken": 1, "in_productie": 1, "niet_gepland": 1}


def test_groepen_per_benchmark():
    tests = [
        {"id": 3, "leverancier": "C", "benchmark_id": 1},
        {"id": 2, "leverancier": "B"},
        {"id": 1, "leverancier": "A", "is_benchmark": True},
        {"id": 4, "leverancier": "D", "benchmark_id": 9},  # benchmark weggefilterd
    ]
    alle = tests + [{"id": 9, "leverancier": "E", "is_benchmark": True}]
    groepen = ov.groepen(tests, alle)
    assert [(bm and bm["id"], [t["id"] for t in lijst]) for bm, lijst in groepen] == [
        (1, [1, 3]), (9, [4]), (None, [2])
    ]
