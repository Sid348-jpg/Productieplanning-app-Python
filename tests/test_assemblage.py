"""Assemblageplanning: PDF-cellen lezen en per week indelen (voorbeelddata, verzonnen)."""
import datetime as dt

from utils.assemblage import orders_uit_regels, per_week, productgroep, regels_uit_tekens


def tekens(x, tekst, top=50):
    return [{"text": c, "x0": x + i * 4, "x1": x + i * 4 + 4, "top": top} for i, c in enumerate(tekst)]


def test_lange_tekst_blijft_bij_de_eigen_cel():
    # De omschrijving loopt door tot in de kolom met het geproduceerde aantal
    pagina = (tekens(24, "7") + tekens(138.8, "P.VB.01")
              + tekens(233.3, "Een heel lange voorbeeldomschrijving") + tekens(373.7, "18"))
    regel = regels_uit_tekens(pagina)[0]
    assert regel["omschrijving"] == "Een heel lange voorbeeldomschrijving"
    assert regel["geproduceerd"] == "18" and regel["artikelnummer"] == "P.VB.01"


def test_alleen_status_7_op_leverdatum():
    basis = {"artikelnummer": "P.VB.01", "aantal": "5", "geproduceerd": "0"}
    orders = orders_uit_regels([
        {**basis, "status": "7", "leverdatum": "12-01-2027"},
        {**basis, "status": "9", "leverdatum": "05-01-2027"},
        {**basis, "status": "7", "leverdatum": "05-01-2027"},
        {"status": "Status"},
    ])
    assert [o["leverdatum"] for o in orders] == ["2027-01-05", "2027-01-12"]
    assert orders[0]["aantal"] == 5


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
