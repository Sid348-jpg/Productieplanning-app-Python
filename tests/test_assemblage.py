"""Assemblageplanning: CSV lezen en per week indelen (voorbeelddata, verzonnen)."""
import datetime as dt

import pytest

from utils.assemblage import lees_calculatie_csv, per_week, productgroep


KOP = ('Status;Calculatienummer;Artikelnummer;Omschrijving;Geproduceerd;"Productie gereed";'
       'Klantnaam;Projectnummer;Productienummer;Leverdatum;Seriegrootte')


def regel(status, leverdatum):
    return f'{status};1;P.VB.01;"Voorbeeld; as";2;;"Voorbeeldklant";1234567;10000001/001;{leverdatum};5'


def test_alleen_status_7_op_leverdatum():
    tekst = "\r\n".join(["\ufeff" + KOP, regel("7", "12-01-2027"), regel("9", "05-01-2027"),
                         regel("7", "05-01-2027")])
    orders = lees_calculatie_csv(tekst)
    assert [o["leverdatum"] for o in orders] == ["2027-01-05", "2027-01-12"]
    assert orders[0]["omschrijving"] == "Voorbeeld; as"
    assert orders[0]["aantal"] == 5 and orders[0]["geproduceerd"] == 2


def test_verkeerd_bestand():
    with pytest.raises(ValueError, match="Kolommen"):
        lees_calculatie_csv("a;b\n1;2")


def test_per_week_te_laat_eerst_en_jaarwissel():
    def o(datum):
        return {"leverdatum": datum, "aantal": 1}
    groepen = per_week([o("2027-01-04"), o(""), o("2026-12-20"), o("2027-01-01")], dt.date(2026, 12, 23))
    assert [(t, l, len(x)) for t, l, x in groepen] == [
        ("Te laat", True, 1), ("Week 53 (2026)", False, 1),
        ("Week 1 (2027)", False, 1), ("Zonder leverdatum", False, 1),
    ]


def test_productgroep():
    assert productgroep("P.THG30.01") == "THG30"
    assert productgroep("VB") == "VB"


def test_pagina_toont_weken(monkeypatch):
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import utils.opslag

    order = {"artikelnummer": "P.VB.01", "omschrijving": "Voorbeeld", "klant": "Voorbeeldklant",
             "project": "1234567", "productienummer": "10000001", "leverdatum": "2020-01-06",
             "aantal": 4, "geproduceerd": 0}
    monkeypatch.setattr(utils.opslag, "laad_gegevens", lambda naam: ([order], "2026-12-01T08:00:00+00:00"))
    pagina = Path(__file__).resolve().parent.parent / "paginas" / "assemblage.py"
    at = AppTest.from_file(str(pagina), default_timeout=30).run()
    assert not at.exception
    assert [x.label for x in at.expander] == ["Te laat · 1 orders · 4 stuks"]
