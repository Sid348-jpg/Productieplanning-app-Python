import pytest

from utils.tarief import (
    VOORBEELD_ALGEMEEN,
    VOORBEELD_PERSOON,
    VOORBEELD_MACHINE,
    bereken,
    bereken_alle,
    loon_per_groep,
    loonkosten_persoon,
    gewerkte_uren_per_plaats,
    inkomen,
    kosten_per_jaar,
    laatste_weken,
    productieve_uren,
)


def test_rekenvoorbeeld_machine_van_300000():
    uitkomst = bereken(VOORBEELD_MACHINE, VOORBEELD_ALGEMEEN, loon_per_uur=45)
    kosten = uitkomst["kosten"]
    assert kosten["afschrijving"] == pytest.approx(27000)
    assert kosten["rente"] == pytest.approx(8250)
    assert kosten["ruimte"] == pytest.approx(2400)
    assert kosten["energie"] == pytest.approx(6300)
    assert kosten["onderhoud"] == pytest.approx(9000)
    assert uitkomst["totaal_kosten"] == pytest.approx(52950)
    assert uitkomst["machine_tarief"] == pytest.approx(52950 / 2800)
    assert uitkomst["kostprijs_tarief"] == pytest.approx(52950 / 2800 + 45)
    assert uitkomst["waarschuwingen"] == []


def test_loonkosten_persoon_rekenvoorbeeld():
    k = loonkosten_persoon(VOORBEELD_PERSOON)
    assert k["basisloon"] == pytest.approx(39000)  # 3000 × 13
    assert k["ploegentoeslag"] == pytest.approx(3900)  # 10% van basis
    assert k["vakantiegeld"] == pytest.approx(3120)  # 8% van alleen de basis
    assert k["werkgeverslasten"] == pytest.approx(13806)  # 30% van 46.020
    assert k["totaal"] == pytest.approx(59826)
    assert k["per_uur"] == pytest.approx(59826 / 1500)


def test_vakantiegeld_niet_over_ploegentoeslag():
    zonder = loonkosten_persoon({**VOORBEELD_PERSOON, "ploegentoeslag_procent": 0})
    met = loonkosten_persoon({**VOORBEELD_PERSOON, "ploegentoeslag_procent": 50})
    assert zonder["vakantiegeld"] == met["vakantiegeld"]


def test_persoon_zonder_uren():
    k = loonkosten_persoon({"salaris_4_weken": 3000})
    assert k["per_uur"] is None
    assert loonkosten_persoon(None)["totaal"] == 0


def test_loon_per_groep_gewogen_naar_uren():
    personeel = [
        {"naam": "a", "groep": "A", "salaris_4_weken": 1000, "productieve_uren_per_jaar": 1000},
        {"naam": "b", "groep": "A", "salaris_4_weken": 2000, "productieve_uren_per_jaar": 500},
        {"naam": "c", "groep": "C", "salaris_4_weken": 1000, "productieve_uren_per_jaar": 1300},
        {"naam": "d", "groep": "C", "salaris_4_weken": 9999},  # geen uren: telt niet mee
    ]
    groepen = loon_per_groep(personeel)
    # A: (13.000 + 26.000) ÷ 1.500 uur = € 26 per uur
    assert groepen["A"]["aantal"] == 2
    assert groepen["A"]["per_uur"] == pytest.approx(26)
    assert groepen["C"]["aantal"] == 1
    assert groepen["C"]["per_uur"] == pytest.approx(10)


def test_operator_bezetting_half_en_onbemand():
    half = bereken({**VOORBEELD_MACHINE, "operator_bezetting": 0.5}, VOORBEELD_ALGEMEEN,
                   loon_per_uur=40.5)
    assert half["operator_per_uur"] == pytest.approx(20.25)
    onbemand = bereken({**VOORBEELD_MACHINE, "operator_bezetting": 0}, VOORBEELD_ALGEMEEN,
                       loon_per_uur=40.5)
    assert onbemand["kostprijs_tarief"] == pytest.approx(onbemand["machine_tarief"])


def test_waarschuwing_als_loonkosten_ontbreken():
    uitkomst = bereken(VOORBEELD_MACHINE, VOORBEELD_ALGEMEEN)
    assert any("Loonkosten" in m for m in uitkomst["waarschuwingen"])


def test_overhead_als_percentage():
    algemeen = {**VOORBEELD_ALGEMEEN, "overhead_methode": "procent",
                "opslag_algemene_kosten_procent": 20, "overhead_per_jaar": 99999}
    u = bereken(VOORBEELD_MACHINE, algemeen, loon_per_uur=45, overhead_per_uur=10)
    assert u["overhead_bedrag_per_uur"] == 0
    assert u["integrale_kostprijs"] == pytest.approx(u["kostprijs_tarief"] * 1.2)


def test_overhead_als_bedrag_verdeeld_over_alle_uren():
    algemeen = {"werkweken_per_jaar": 50, "benutting_procent": 100,
                "overhead_methode": "bedrag", "opslag_algemene_kosten_procent": 20,
                "overhead_per_jaar": 30000}
    machines = {"DR004": {"productieve_uren_per_jaar": 1000}, "FR003": {"onderhoud_per_jaar": 1}}
    plaatsen = {"DR004": {"week_capa": 60, "groep": "A"}, "FR003": {"week_capa": 40, "groep": "C"}}
    uitkomsten, per_uur, totaal = bereken_alle(machines, algemeen, {}, plaatsen)
    # 1000 uur + 40 × 50 = 3000 uur; € 30.000 ÷ 3000 = € 10 per uur
    assert totaal == pytest.approx(3000)
    assert per_uur == pytest.approx(10)
    assert uitkomsten["DR004"]["integrale_kostprijs"] == pytest.approx(10)
    assert uitkomsten["DR004"]["overhead_procent_per_uur"] == 0


def test_overhead_beide():
    algemeen = {**VOORBEELD_ALGEMEEN, "overhead_methode": "beide",
                "opslag_algemene_kosten_procent": 10}
    u = bereken(VOORBEELD_MACHINE, algemeen, loon_per_uur=45, overhead_per_uur=5)
    assert u["integrale_kostprijs"] == pytest.approx(u["kostprijs_tarief"] * 1.1 + 5)


def test_loon_per_machinegroep():
    machines = {p: {"productieve_uren_per_jaar": 100, "operator_bezetting": 1}
                for p in ("DR004", "FR003")}
    plaatsen = {"DR004": {"week_capa": 60, "groep": "A"}, "FR003": {"week_capa": 60, "groep": "C"}}
    uitkomsten, _, _ = bereken_alle(machines, {}, {"A": 30, "C": 60}, plaatsen)
    assert uitkomsten["DR004"]["operator_per_uur"] == pytest.approx(30)
    assert uitkomsten["FR003"]["operator_per_uur"] == pytest.approx(60)


def test_verkooptarief_alleen_als_het_aan_staat():
    uit = bereken(VOORBEELD_MACHINE, {**VOORBEELD_ALGEMEEN, "winst_procent": 10}, loon_per_uur=45)
    assert uit["verkoop_tarief"] is None
    assert uit["waarde_tarief"] == pytest.approx(uit["integrale_kostprijs"])
    aan = bereken(VOORBEELD_MACHINE, {**VOORBEELD_ALGEMEEN, "winst_procent": 10,
                                      "verkooptarief_tonen": True}, loon_per_uur=45)
    assert aan["verkoop_tarief"] == pytest.approx(aan["integrale_kostprijs"] * 1.1)
    assert aan["verwachte_waarde"] == pytest.approx(2800 * aan["verkoop_tarief"])


def test_productieve_uren_handmatig_gaat_voor():
    algemeen = {"werkweken_per_jaar": 46, "benutting_procent": 80}
    assert productieve_uren({"productieve_uren_per_jaar": 1500}, algemeen, 60) == (1500, "handmatig")


def test_productieve_uren_uit_weekcapa():
    algemeen = {"werkweken_per_jaar": 46, "benutting_procent": 80}
    uren, bron = productieve_uren({}, algemeen, 60)
    assert uren == pytest.approx(60 * 46 * 0.8)
    assert bron == "capaciteit"


def test_geen_uren_geen_tarief_en_waarschuwing():
    uitkomst = bereken({"aanschafprijs": 100000, "levensduur_jaren": 10}, {}, 0)
    assert uitkomst["uren_bron"] == "onbekend"
    assert uitkomst["machine_tarief"] is None
    assert uitkomst["integrale_kostprijs"] is None
    assert any("Productieve uren" in m for m in uitkomst["waarschuwingen"])
    assert inkomen(100, uitkomst["waarde_tarief"]) is None


def test_levensduur_ontbreekt_geen_afschrijving():
    kosten = kosten_per_jaar({"aanschafprijs": 100000}, {}, 1000)
    assert kosten["afschrijving"] == 0
    uitkomst = bereken({"aanschafprijs": 100000, "productieve_uren_per_jaar": 1000}, {})
    assert any("Levensduur" in m for m in uitkomst["waarschuwingen"])


def test_restwaarde_hoger_dan_aanschaf_geeft_waarschuwing():
    machine = {"aanschafprijs": 1000, "restwaarde": 2000, "levensduur_jaren": 5,
               "productieve_uren_per_jaar": 100}
    assert any("Restwaarde" in m for m in bereken(machine, {})["waarschuwingen"])


def test_lege_en_foute_waarden_tellen_als_nul():
    machine = {"aanschafprijs": None, "restwaarde": "", "onderhoud_per_jaar": float("nan"),
               "gereedschap_per_jaar": "abc", "productieve_uren_per_jaar": 100}
    assert bereken(machine, {})["totaal_kosten"] == 0


def test_gewerkte_uren_laatste_weken_en_oude_plaatsen():
    regels = [
        {"bewerkingsplaats": "DR004", "jaarWeek": "2026-01", "uren": 10},
        {"bewerkingsplaats": "DR004", "jaarWeek": "2026-02", "uren": 5},
        {"bewerkingsplaats": "DR0041", "jaarWeek": "2026-02", "uren": 3},
        {"bewerkingsplaats": "", "jaarWeek": "2026-02", "uren": 99},
    ]
    weken = laatste_weken(regels, 1)
    assert weken == {"2026-02"}
    omzetten = {"DR0041": "DR0042"}.get
    uren = gewerkte_uren_per_plaats(regels, weken, omzetten=lambda p: omzetten(p, p))
    assert uren == {"DR004": 5, "DR0042": 3}
    assert gewerkte_uren_per_plaats(regels)["DR004"] == 15
