"""Status per machine op de plattegrond: lampkleur en de order die erop loopt (voorbeelddata)."""

from utils import kaart_stijl as ks
from utils.plattegrond_tekening import bovenaanzicht
from utils.status import GESTOPT, IN_PRODUCTIE, ONDERHOUD, STORING, toestand_per_machine

GEEN = (set(), set())


def start(order, plaats, gestart, gestopt=None, machine=None, **extra):
    return {"productieordernr": order, "bewerkingsplaats": plaats, "machine": machine,
            "gestart_op": gestart, "gestopt_op": gestopt, "artikelnummer": "VB-ART-1", **extra}


def test_lopende_order_is_groen_met_order():
    uit = toestand_per_machine({"FR001"}, [start("11111", "FR001", "2026-12-01T07:00")], set(), GEEN, GEEN)
    assert uit["FR001"]["status"] == IN_PRODUCTIE
    assert [r["productieordernr"] for r in uit["FR001"]["orders"]] == ["11111"]


def test_gestopt_niet_gereed_is_gestopt_en_gereed_is_niets():
    starts = [start("22222", "VT002", "2026-12-01T07:00", "2026-12-01T09:00")]
    assert toestand_per_machine({"VT002"}, starts, set(), GEEN, GEEN)["VT002"]["status"] == GESTOPT
    leeg = toestand_per_machine({"VT002"}, starts, {("22222", "VT002")}, GEEN, GEEN)["VT002"]
    assert leeg == {"status": "", "orders": []}


def test_storing_en_onderhoud_gaan_voor_lopende_order():
    starts = [start("11111", "FR001", "2026-12-01T07:00")]
    assert toestand_per_machine({"FR001"}, starts, set(), ({"FR001"}, set()), GEEN)["FR001"]["status"] == STORING
    assert toestand_per_machine({"FR001"}, starts, set(), GEEN, ({"FR001"}, set()))["FR001"]["status"] == ONDERHOUD


def test_twee_machines_op_een_plaats_apart():
    starts = [start("33333", "DR0042", "2026-12-01T07:00", machine="Sprint 65-2")]
    uit = toestand_per_machine({"Sprint 65-2", "Sprint 65-3"}, starts, set(), (set(), {"Sprint 65-3"}), GEEN)
    assert uit["Sprint 65-2"]["status"] == IN_PRODUCTIE
    assert uit["Sprint 65-3"]["status"] == STORING and uit["Sprint 65-3"]["orders"] == []


def test_buiten_status_en_verhuisde_bewerking_tellen_niet():
    starts = [start("44444", "DR004", "2026-12-01T07:00", buiten_status=True),
              start("55555", "DR003", "2026-12-01T07:00", "2026-12-01T08:00"),
              start("55555", "DR003", "2026-12-01T09:00", machine="DR004")]
    uit = toestand_per_machine({"DR004", "DR003"}, starts, set(), GEEN, GEEN)
    assert [r["productieordernr"] for r in uit["DR004"]["orders"]] == ["55555"]
    assert uit["DR003"]["status"] == ""


def test_plattegrond_toont_orderkaartje_onder_de_machine():
    svg = bovenaanzicht({}, toestand={"P90": {"lamp": ks.GROEN, "orders": [("12345", "VB-A"), ("67890", "VB-B")]}})
    assert "PO 12345 +1" in svg and "VB-A" in svg and ks.GROEN in svg
    assert "geen order" in svg
    assert 'data-midden="1"' in svg
    assert "12345" not in bovenaanzicht({})


def test_tegel_css_zonder_achtergrond_van_de_pagina():
    assert ".ks-tegel" in ks.TEGEL_CSS and "stAppViewContainer" not in ks.TEGEL_CSS


def test_freesmachine_heeft_twee_orderkaartjes():
    svg = bovenaanzicht({}, toestand={"H50-1": {"lamp": ks.GROEN, "orders": [("11111", "VB-A"), ("22222", "VB-B")]}})
    assert "PO 11111<" in svg and "PO 22222<" in svg
