"""Geproduceerd, goed en afkeur per order (verzonnen voorbeelddata)."""
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.afkeur_telling import tel_alles, tel_order


def reg(order, plaats, goed, afkeur, **extra):
    return {"productieordernr": order, "bewerkingsplaats": plaats, "machine": plaats, "artikelnummer": "VB-1",
            "aantal_goed": goed, "totaal_afkeur": afkeur, **extra}


DRIE_STAPPEN = [reg("1001", "DR004", 98, 2), reg("1001", "VT002", 97, 1), reg("1001", "WAS001", 97, 0)]


STAPPEN_EIGEN_NUMMER = [
    {**r, "productieordernr": f"1001/0{i}0"} for i, r in enumerate(DRIE_STAPPEN, start=1)]


def test_onderdelen_tellen_een_keer():
    assert tel_order(DRIE_STAPPEN) == (100, 97, 3)


def test_laatste_stap_nog_bezig():
    assert tel_order(DRIE_STAPPEN[:2] + [reg("1001", "WAS001", 50, 0)]) == (100, 97, 3)


def test_zelfde_bewerking_in_delen_telt_op():
    assert tel_order([reg("1", "DR004", 40, 0), reg("1", "DR004", 58, 2)]) == (100, 98, 2)


def test_leeg_en_nan():
    assert tel_order([]) == (0, 0, 0)
    assert tel_order([reg("1", "DR004", float("nan"), None)]) == (0, 0, 0)


def test_alle_orders_en_excelregels_samen():
    stappen = DRIE_STAPPEN + [reg("1002", "DR004", 50, 0)]
    assert tel_alles(stappen) == (150, 147, 3)
    excel = [reg("Excel 01-01-2026", "DR004", 9, 1, sleutel=f"excel-{i}") for i in range(2)]
    assert tel_alles(stappen + excel) == (170, 165, 5)


def test_stappen_met_eigen_nummer_zijn_een_order():
    assert tel_alles(STAPPEN_EIGEN_NUMMER) == (100, 97, 3)


def _pagina():
    import streamlit as st
    st.session_state.supabase = st.session_state.nep_db
    exec(open("paginas/afkeur.py", encoding="utf-8").read(), {"__name__": "__main__"})


def test_pagina_non_conformiteiten():
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["nep_db"] = NepSupabase({
        "afkeur_registraties": [dict(r) for r in DRIE_STAPPEN], "afkeur_historie": [], "gegevens": []})
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert ">100<" in tekst and ">97<" in tekst and "3,0%" in tekst
    at.selectbox[1].set_value("VT002").run()  # één machine: alleen die bewerking
    assert ">98<" in " ".join(h.value for h in at.get("html"))


def _venster():
    import streamlit as st
    from components.artikel_details import artikel_details
    st.session_state.supabase = st.session_state.nep_db
    artikel_details("VB-1")


def test_artikelvenster_voorraad():
    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["nep_db"] = NepSupabase({"afkeur_registraties": [dict(r) for r in DRIE_STAPPEN]})
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert "Geproduceerd: 100" in tekst and "Afkeur: 3 (3,0%)" in tekst


def test_pagina_en_venster_met_stappen_met_eigen_nummer():
    db = {"afkeur_registraties": [dict(r) for r in STAPPEN_EIGEN_NUMMER], "afkeur_historie": [], "gegevens": []}
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["nep_db"] = NepSupabase(db)
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert "3,0%" in tekst and "order 1001<" in tekst and "1 orders" in tekst

    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["nep_db"] = NepSupabase(db)
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert tekst.count("Geproduceerd: 100<") == 3 and tekst.count("Afkeur: 3 (3,0%)") == 3


def test_pce_in_venster_bij_nummer_met_schuine_streep(monkeypatch):
    import components.artikel_details as ad
    monkeypatch.setattr(ad, "bereken_pce", lambda *a, **k: {"1001": {"pce": 40.0}, "1002": {"pce": 60.0}})
    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["nep_db"] = NepSupabase({
        "afkeur_registraties": [dict(r) for r in STAPPEN_EIGEN_NUMMER] + [reg("1002", "DR004", 5, 0)]})
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert tekst.count("PCE: 40,0%") == 3 and tekst.count("PCE: 60,0%") == 1
    assert ">50,0%<" in tekst  # gemiddelde: elke order één keer
