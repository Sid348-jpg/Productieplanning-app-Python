"""Assemblageplanning: CSV lezen en als draaitabel indelen (voorbeelddata, verzonnen)."""
import datetime as dt
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from utils import assemblage as a
from utils.assemblage_print import maak_pdf

KOP = ('Status;Artikelnummer;Omschrijving;Geproduceerd;"Productie gereed";Klantnaam;'
       'Projectnummer;Productienummer;Leverdatum;Seriegrootte;"Tandwielset (TWS)";"1 kΩ"')
VANDAAG = dt.date(2026, 12, 23)


def regel(status, artikel, datum, aantal=5, gemaakt=0):
    return f'{status};{artikel};"GW; voorbeeld";{gemaakt};{datum};Klant;1;10/001;{datum};{aantal};;True'


def lees(*regels):
    return a.lees_calculatie_csv("\r\n".join(["\ufeff" + KOP, *regels]))


def test_open_en_gereed():
    orders = lees(regel("7", "P.GW10", "05-01-2027", 5, 2), regel("E", "P.GW10", "05-01-2027"),
                  regel("E", "P.GW20", "21-12-2026", 4, 4), regel("7", "P.THG30", "05-01-2027", 4, 4),
                  KOP)
    assert [(o["artikelnummer"], o["nog"]) for o in orders] == [("P.GW10", 3), ("P.GW20", 0)]
    assert orders[0]["pm_tws"] == "1 kΩ" and orders[0]["omschrijving"] == "GW; voorbeeld"


def test_soorten():
    assert a.is_gw("P.GW10.3", "") and a.is_gw("P.FH.1", "GW30") and a.is_gw("P.X", "KL300 0.8")
    assert not a.is_gw("P.GXP10.DE.01", "") and not a.is_gw("P.FH.1", "Kabel")
    assert a.is_thg("P.THG30.R1") and not a.is_thg("P.THG.KAB.1") and a.is_lak("P.LAK.RAL1")


def test_thg_alleen_gekozen_reeksen():
    for artikel in ("P.THG40.L1", "p.thg30.2.L1", "P.THG30.3.L1", "P.THG30.R1", "P.THG40.R1",
                    "P.THG25RK60.S1100", "P.THG55.1", "P.THG76.1", "SP.THG24S.32.S750", "SP.THG49S.32.S750"):
        assert a.is_thg(artikel), artikel
    for artikel in ("P.THG30.L1", "P.THG30.1.L1", "P.THG50.R1", "P.TH1", "P.THG30.RB", "p.thg30.rb1", "P.THG40.R.KAB.1",
                    "SP.THG25R.SP+.UNIT.V1.SET"):
        assert not a.is_thg(artikel), artikel


def test_planning_weken_vooruit():
    orders = lees(regel("7", "P.GW1", "01-12-2026"), regel("7", "P.GW2", "08-01-2027"),
                  regel("7", "P.GW3", "22-01-2027"), regel("7", "P.GW4", "25-01-2027"),
                  regel("7", "P.THG40.L1", "05-01-2027"), regel("7", "P.THG40.L2", "25-01-2027"))
    assert [o["artikelnummer"] for o in a.planning_keuze(orders, "gw", VANDAAG)] == ["P.GW1", "P.GW2", "P.GW3"]
    assert [o["artikelnummer"] for o in a.planning_keuze(orders, "thg", VANDAAG)] == ["P.THG40.L1"]


def test_draaitabel_met_totalen():
    orders = lees(regel("7", "P.GW1", "05-01-2027"), regel("7", "P.GW1", "05-01-2027", 2),
                  regel("7", "P.GW2", "29-12-2026", 1))
    kolommen, rijen = a.draaitabel(orders, [("Artikel", "artikelnummer")], a.dag_kolom)
    assert kolommen == ["wk 53 · di 29-12", "wk 1 · di 05-01"]
    assert rijen[0]["wk 1 · di 05-01"] == 7 and rijen[-1]["Artikel"] == "Totaal"
    assert rijen[-1]["Totaal"] == 8


def test_verkeerd_bestand():
    with pytest.raises(ValueError, match="Kolommen"):
        a.lees_calculatie_csv("a;b\n1;2")


def test_pagina_toont_tabbladen(monkeypatch):
    import utils.opslag

    orders = lees(regel("7", "P.GW1", "05-01-2027"))
    monkeypatch.setattr(utils.opslag, "laad_gegevens", lambda naam: (orders, "2026-12-01T08:00:00+00:00"))
    pagina = Path(__file__).resolve().parent.parent / "paginas" / "assemblage.py"
    at = AppTest.from_file(str(pagina), default_timeout=30).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Planning GW", "Planning THG", "Overzicht GW", "Overzicht THG", "Gereed GW"]


@pytest.mark.parametrize("email", ["marcin.kurian@degierdrivesystems.com", "collega@voorbeeld.nl"])
def test_pagina_openen_per_gebruiker(monkeypatch, email):
    import utils.opslag

    orders = lees(regel("7", "P.GW1", "05-01-2027"))
    monkeypatch.setattr(utils.opslag, "laad_gegevens", lambda naam: (orders, "2026-12-01T08:00:00+00:00"))
    pagina = Path(__file__).resolve().parent.parent / "paginas" / "assemblage.py"
    at = AppTest.from_file(str(pagina), default_timeout=30)
    at.session_state["gebruiker"] = email
    at.run()
    assert not at.exception


def test_print_pdf():
    orders = lees(regel("7", "P.GW1", "05-01-2027"))
    velden = [("Artikel", "artikelnummer"), ("PM+TWS", "pm_tws")]
    kolommen, rijen = a.draaitabel(orders, velden, a.dag_kolom)
    breed = [f"wk {i} · ma 01-01" for i in range(60)]  # meer dagen dan op één vel passen
    pdf = maak_pdf("Titel", "Onder", [("", ["Artikel", "PM+TWS"] + kolommen + ["Totaal"], 2, rijen),
                                      ("Breed", ["Artikel"] + breed + ["Totaal"], 1, rijen),
                                      ("Leeg", ["Artikel", "Totaal"], 1, [])])
    assert pdf.startswith(b"%PDF")
    lang = rijen[:-1] * 200 + rijen[-1:]  # veel meer regels en dagen dan op één vel passen
    een = maak_pdf("Titel", "Onder", [("", ["Artikel"] + breed + ["Totaal"], 1, lang)], een_pagina=True)
    assert een.count(b"/Type /Page\n") == 1


def test_een_vinkje_tegelijk():
    assert a.nieuwe_status(None, {"Spuiten": True}) == "spuiten"
    assert a.nieuwe_status("bouwen", {"Klaar": True}) == "klaar"
    assert a.nieuwe_status("klaar", {"Klaar": False}) is None
    assert a.nieuwe_status("klaar", {"Spuiten": False}) == "klaar"
    assert a.sleutel({"Klant": "Totaal"}) is None
    assert a.sleutel({"Artikelnummer": "P.GW1", "Productienr.": "10/001"}) == ("10/001", "P.GW1")


def test_pagina_met_vinkjes(monkeypatch):
    import utils.assemblage_opslag
    import utils.opslag

    orders = lees(regel("7", "P.GW1", "05-01-2027"), regel("7", "P.THG40.L1", "05-01-2027"))
    monkeypatch.setattr(utils.opslag, "laad_gegevens", lambda naam: (orders, "2026-12-01T08:00:00+00:00"))
    monkeypatch.setattr(utils.assemblage_opslag, "laad_status", lambda: {("10/001", "P.GW1"): "spuiten"})
    pagina = Path(__file__).resolve().parent.parent / "paginas" / "assemblage.py"
    at = AppTest.from_file(str(pagina), default_timeout=30).run()
    assert not at.exception
    assert any("Spuiten" in m.value for m in at.markdown)
    assert any("Start order" in m.value for m in at.markdown)


def test_thg_twee_vinkjes():
    thg = a.STATUSSEN_THG
    assert [kopje for _, kopje, _, _ in thg] == ["Start order", "Order klaar"]
    assert a.nieuwe_status(None, {"Start order": True}, thg) == "bouwen"
    assert a.nieuwe_status("bouwen", {"Order klaar": True}, thg) == "klaar"
    assert a.nieuwe_status("klaar", {"Order klaar": False}, thg) is None


def test_vaste_tabel():
    rijen = [{"Artikelnummer": "P.GW1", "Productienr.": "10/001", "Totaal": 5},
             {"Artikelnummer": "Totaal", "Totaal": 5}]
    namen = ["Artikelnummer", "Productienr.", "Totaal"]
    uit = a.tabel_html(namen, rijen, 2, {("10/001", "P.GW1"): "spuiten"}, mag=True)
    plek = [uit.index(f">{kopje}</th>") for kopje in ("Bouw", "Spuit", "Afb.", "Klaar")]
    assert plek == sorted(plek)
    assert uit.count("checkbox") == 4 and uit.count(" checked") == 1 and "disabled" not in uit
    assert "disabled" in a.tabel_html(namen, rijen, 2, {}, mag=False)
    assert "checkbox" not in a.tabel_html(namen, rijen, 2)
    smal = a.tabel_html(["Artikelnummer", "wk 1 · di 05-01"], [], 1, smal=True)
    assert 'class="smal"' in smal and "wk 1<br>di 05-01" in smal


def test_vak_statussen_alleen_als_alle_orders_gelijk_zijn():
    orders = [{"klant": k, "productienummer": p, "artikelnummer": "A", "productie_gereed": "2027-01-04"}
              for k, p in [("x", "1"), ("x", "2"), ("y", "3"), ("y", "4"), ("z", "5")]]
    statussen = {("1", "A"): "klaar", ("2", "A"): "klaar", ("3", "A"): "klaar"}
    vakken = a.vak_statussen(orders, [("Klantnaam", "klant")], a.week_kolom, statussen)
    assert vakken == {(("x",), "wk 1-2027"): "klaar"}
    html_ = a.tabel_html(["Klantnaam", "wk 1-2027", "Totaal"],
                         [{"Klantnaam": "x", "wk 1-2027": 2, "Totaal": 2},
                          {"Klantnaam": "Totaal", "wk 1-2027": 2, "Totaal": 2}], 1, vakken=vakken)
    assert html_.count("background:#C0DD97") == 1


def test_niet_spuiten():
    for artikel in ("P.KL300.1", "P.HO16001100", "p.mw120.x", "P.GWM.1", "P.GXP20"):
        assert not a.wordt_gespoten(artikel)
    assert a.wordt_gespoten("P.GW40")
    rijen = [{"Artikelnummer": "P.GXP20", "Productienr.": "10/001", "Totaal": 1},
             {"Artikelnummer": "Totaal", "Totaal": 1}]
    namen = ["Artikelnummer", "Productienr.", "Totaal"]
    uit = a.tabel_html(namen, rijen, 2, {}, mag=True)
    assert uit.count("checkbox") == 3 and 'data-status="spuiten"' not in uit
    gezet = a.tabel_html(namen, rijen, 2, {("10/001", "P.GXP20"): "spuiten"}, mag=True)
    assert 'data-status="spuiten" checked' in gezet
