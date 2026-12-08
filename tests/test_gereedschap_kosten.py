# Gereedschapskosten per order (utils/gereedschap_kosten.py) met verzonnen voorbeeldcijfers.
from utils.gereedschap_kosten import (
    heeft_boekingen,
    kosten_per,
    kosten_per_order,
    kosten_per_stuk,
    orders_zonder_boekingen,
    prijzen_van,
)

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


# ---- per bewerking, machine en machinegroep ----
BOEKINGEN = [
    {"ordernummer": "100", "code": "A", "aantal": 2, "bewerkingsplaats": "DR0042",
     "machine": "Sprint 65-3", "geboekt_op": "2026-12-03T08:00:00+00:00"},
    {"ordernummer": "100", "code": "B", "aantal": 4, "bewerkingsplaats": "FR001",
     "machine": "FR001", "geboekt_op": "2026-12-04T08:00:00+00:00"},
    {"ordernummer": "200", "code": "A", "aantal": 1, "geboekt_op": "2026-12-05T08:00:00+00:00"},
]


def test_kosten_per_bewerking():
    uit = kosten_per(BOEKINGEN, PRIJZEN, "Bewerking")
    assert uit["100 · DR0042"]["kosten"] == 20.0
    assert uit["100 · FR001"]["kosten"] == 10.0
    assert uit["200 · Onbekend"]["kosten"] == 10.0


def test_kosten_per_machine_en_groep():
    per_machine = kosten_per(BOEKINGEN, PRIJZEN, "Machine")
    assert per_machine["Sprint 65-3"]["kosten"] == 20.0
    assert per_machine["Onbekend"]["kosten"] == 10.0
    per_groep = kosten_per(BOEKINGEN, PRIJZEN, "Machinegroep")
    assert per_groep["A - Draaien"]["kosten"] == 20.0
    assert per_groep["C - Frezen"]["kosten"] == 10.0
    assert per_groep["Onbekend"]["kosten"] == 10.0


def test_heeft_boekingen():
    assert heeft_boekingen(BOEKINGEN, "100")
    assert not heeft_boekingen(BOEKINGEN, "999")


def test_orders_zonder_boekingen_alleen_vanaf_de_eerste_boeking():
    runs = [
        {"productieordernr": "100", "gestart_op": "2026-12-03T09:00:00+00:00", "machine": "FR001"},
        {"productieordernr": "300", "gestart_op": "2026-12-06T09:00:00+00:00", "machine": "FR002",
         "artikelnummer": "F.9"},
        {"productieordernr": "400", "gestart_op": "2026-11-01T09:00:00+00:00", "machine": "FR003"},
    ]
    uit = orders_zonder_boekingen(runs, BOEKINGEN)
    assert [r["order"] for r in uit] == ["300"]  # 100 heeft boekingen, 400 was eerder
    assert uit[0]["machines"] == "FR002"
    assert orders_zonder_boekingen(runs, []) == []  # nog niets geboekt: geen lijst


def test_snijkanten_worden_opgeteld_en_kosten_blijven_aantal_keer_prijs():
    boekingen = [
        {"ordernummer": "100", "code": "A", "aantal": 3, "snijkanten_gebruikt": 8},
        {"ordernummer": "100", "code": "A", "aantal": 1, "snijkanten_gebruikt": None},
    ]
    uit = kosten_per(boekingen, PRIJZEN, "Order")["100"]
    assert uit["snijkanten"] == 8
    assert uit["kosten"] == 40.0  # 4 platen x prijs, snijkanten tellen niet in de kosten


def test_nieuw_en_nageslepen_prijs():
    from utils.gereedschap_kosten import kosten_per, prijzen_van
    # Verzonnen voorbeeldprijzen; 0 telt als geen prijs
    prijzen = prijzen_van([{"code": "F", "prijs": 10, "prijs_nageslepen": 6},
                           {"code": "G", "prijs": 0, "prijs_nageslepen": None}])
    assert prijzen == {"F": 10.0, "F · nageslepen": 6.0}
    boekingen = [
        {"ordernummer": "1", "code": "F", "aantal": 2},
        {"ordernummer": "1", "code": "F", "aantal": 1, "nageslepen": True},
        {"ordernummer": "1", "code": "G", "aantal": 1, "nageslepen": True},
    ]
    regel = kosten_per(boekingen, prijzen)["1"]
    assert regel["kosten"] == 2 * 10 + 1 * 6
    assert regel["zonder_prijs"] == {"G · nageslepen"}
