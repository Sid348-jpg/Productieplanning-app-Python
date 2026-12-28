# Machines, uren en uitbesteding per artikel uit eerdere orders (utils/artikel_route.py), en het
# importeren van inkoop en uitbesteding op Beheer. Alles verzonnen; de database is nagebootst.
import datetime as dt

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import artikel_route as ar
from utils import levertijd_gegevens as lg

KOP = [("Besteld", 9), ("Ontvangen", 11), ("Kostensoort", 13), ("Productienr", 13), ("CalcNr", 9), ("Ink.nr.", 9),
       ("Omschrijving", 26), ("Prijs/Eenheid", 15), ("Datum ingevoerd", 21), ("Datum verwacht", 16),
       ("Datum ontvangen", 17), ("Leverancier", 20)]


def bestand(*regels):
    rijen = [{k: k for k, _ in KOP}, *regels]
    return "\r\n".join("".join(str(r.get(k, "")).ljust(b) for k, b in KOP) for r in rijen).encode("utf-16")


def ub(nr, calc, omschrijving="Inductie harden", ontvangen="22-03-2027"):
    return {"Besteld": "J", "Ontvangen": "J", "Kostensoort": "3012", "Productienr": nr, "CalcNr": calc,
            "Omschrijving": omschrijving, "Prijs/Eenheid": "€ 9,99", "Datum ingevoerd": "01-02-2027 08:00:00",
            "Datum verwacht": "20-03-2027", "Datum ontvangen": ontvangen, "Leverancier": "Voorbeeld BV"}


def uur(calc, plaats, uren, dag):
    return {"calculatienummer": calc, "bewerkingsplaats": plaats, "uren": uren, "datum": f"{dag:02d}-03-2027"}


def orde(nr, artikel="F.VB.06IH", aantal=100, dag=2, ja=True):
    return {"productienummer": nr, "artikelnummer": artikel, "geproduceerd": aantal, "geproduceerd_ja": ja,
            "inproductiedatum": f"2027-03-{dag:02d}"}


def test_koppeling_uit_kolomnamen():
    tekst = bestand(ub("101/001", "501"), ub("102", "")).decode("utf-16")
    assert ar.lees_koppeling(tekst) == {"101": "501"}
    assert ar.lees_koppeling("ProductieNummer  CalculatieNr  Status\n103/001          503           1") == {"103": "503"}
    assert ar.lees_koppeling("Artikelnummer  Voorraad\nVB             1") == {}


@pytest.mark.parametrize("artikel, naam", [
    ("F.VB.06IH", "Inductie harden"), ("F.VB.06IH_V2", "Inductie harden"), ("F.VB.20CH", "Inzetharden"),
    ("F.VB.02EZ", "Verzinken"), ("F.VB.06", "")])
def test_uitbesteding_volgens_artikel(artikel, naam):
    assert ar.uitbesteding_volgens_artikel(artikel) == naam


def _eerder(geproduceerd, historie, koppeling):
    return ar.eerdere_orders(koppeling, historie, ar.boekingen_per_calculatie(geproduceerd))


def test_stappen_met_uren_naar_aantal_en_uitbesteding_als_laatste():
    eerder = _eerder(
        [uur("a", "DR004", 10, 2), uur("a", "DR004", 10, 3), uur("a", "VT003", 5, 8), uur("a", "WAS001", 1, 8),
         uur("b", "DR003", 30, 10), uur("b", "VT004", 10, 12), uur("b", "CONT01", 3, 12)],
        [orde("1/001", aantal=100), orde("2", aantal=200, dag=9)], {"1": "a", "2": "b"})["F.VB.06IH"]
    stappen = ar.stappen_voor("F.VB.06IH", 400, eerder)
    # Draaien: 0,2 en 0,15 uur per stuk -> middelste 0,175; de nieuwste order liep op de reservemachine
    assert stappen == [
        {"soort": "machine", "plaats": "DR004", "uren": 70}, {"soort": "machine", "plaats": "VT004", "uren": 20},
        {"soort": "machine", "plaats": "WAS001", "uren": 4}, {"soort": "uitbesteding", "bewerking": "Inductie harden"}]


def test_orders_die_niet_meetellen():
    geproduceerd = [uur("a", "DR004", 10, 2), uur("b", "DR004", 10, 2), uur("c", "DR004", 10, 2)]
    historie = [orde("1", ja=False), {**orde("2"), "inproductiedatum": "2027-01-04"}, orde("3", aantal=0), orde("4")]
    assert _eerder(geproduceerd, historie, {"1": "a", "2": "b", "3": "c"}) == {}  # 4 is niet gekoppeld
    assert ar.stappen_voor("X", 10, []) == []


@pytest.fixture
def db(monkeypatch):
    nep = NepSupabase({
        "gegevens": [{"naam": "geproduceerd", "bijgewerkt": "", "data": [
            uur("501", "DR004", 20, 2), uur("501", "VT003", 5, 4)]}],
        "orderhistorie": [orde("101/001")], "uitbesteding": [], "inkoop_levertijden": [],
    })
    st.cache_data.clear()
    st.session_state["supabase"] = nep
    yield nep
    st.cache_data.clear()


def _beheer():
    import streamlit as st
    from components.beheer_inkoop import inkoop_importeren
    st.session_state.setdefault("import_teller", 0)
    inkoop_importeren()


def test_importeren_en_daarna_stappen_voor_nieuwe_order(db):
    at = AppTest.from_function(_beheer, default_timeout=60)
    at.session_state["supabase"] = db
    at.run()
    at.file_uploader[0].upload("TOTINKOOP_UB_IH.txt", bestand(ub("101", "501")), "text/plain").run()
    assert "1 gekoppelde" in at.info[0].value
    at.button(key="knop_inkoop").click().run()
    assert not at.exception and not at.error
    rij = db.tabellen["uitbesteding"][0]
    assert rij["ontvangen"] == "2027-03-22" and not any("9,99" in str(v) or "9.99" in str(v) for v in rij.values())
    st.cache_data.clear()

    nieuw = {"order": "9", "artikel": "F.VB.06IH", "aantal": 200, "stappen": []}
    onbekend = {**nieuw, "artikel": "F.ANDER"}
    gevuld, leeg = lg.vul_stappen([nieuw, onbekend])
    assert [s.get("plaats") or s["bewerking"] for s in gevuld["stappen"]] == ["DR004", "VT003", "Inductie harden"]
    assert (gevuld["stappen"][0]["uren"], gevuld["eerdere_orders"], leeg["stappen"]) == (40, 1, [])


def test_verkeerd_bestand_geeft_melding(db):
    at = AppTest.from_function(_beheer, default_timeout=60)
    at.session_state["supabase"] = db
    at.run()
    at.file_uploader[0].upload("anders.txt", b"iets", "text/plain").run()
    assert "overgeslagen" in at.error[0].value and not at.button
