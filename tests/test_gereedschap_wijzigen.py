# Tests voor wijzigen en verwijderen van een test in het venster
# (components/gereedschap_wijzigen.py). Nep-database, nooit de echte Supabase.
from streamlit.testing.v1 import AppTest

from tests.test_gereedschap_pagina import _NepGereedschapDb, _venster


class _Verwijderd:
    def __init__(self, opslag):
        self.opslag, self.paden = opslag, []

    def __call__(self, paden):
        self.paden += paden
        return []


def _db():
    db = _NepGereedschapDb()
    db.tabellen["leveranciers"] += [{"id": 1, "naam": "Sandvik"}, {"id": 2, "naam": "Iscar"}]
    db.tabellen["gereedschap_parameters"] += [
        {"id": 1, "bewerking": "Draaien", "naam": "Koelmiddeldruk", "eenheid": "bar", "volgorde": 1}]
    db.tabellen["gereedschap_testen"] += [
        {"id": 5, "bewerking": "Draaien", "soort_bewerking": "Voordraaien", "datum": "2026-11-30", "leverancier": "Sandvik",
         "gereedschap_type": "Wisselplaat", "vc": 220, "voeding_f": 0.25, "standtijd": 120,
         "standtijd_eenheid": "stuks", "aantal_snijkanten": 4, "prijs": 12,
         "parameters": {"Oud veld": "x"}, "fotos": ["fotos/a.jpg", "fotos/b.jpg"],
         "is_benchmark": True},
    ]
    db.storage.remove = _Verwijderd(db.storage)
    return db


def _open(db, test_id=5):
    from utils import gereedschap_opslag as op
    op.laad_leveranciers.clear()
    op.laad_parameters.clear()
    at = AppTest.from_function(_venster, args=(test_id,), default_timeout=30)
    at.session_state["supabase"] = db
    at.run()
    assert not at.exception
    return at


def test_wijzigen_slaat_velden_op():
    db = _db()
    at = _open(db)
    at.number_input(key="gt_w_vc_5").set_value(250.0)
    at.selectbox(key="gt_w_leverancier_5").set_value("Iscar")
    at.text_input(key="gt_w_materiaal_5").set_value("42CrMo4")
    at.text_input(key="gt_w_par_Koelmiddeldruk_5").set_value("40")
    at.text_input(key="gt_w_par_Oud veld_5").set_value("")
    at.multiselect(key="gt_w_fotos_weg_5").set_value(["fotos/a.jpg"])
    next(b for b in at.button if b.label == "Wijzigingen opslaan").click().run()
    assert not at.exception
    t = db.tabellen["gereedschap_testen"][0]
    assert t["vc"] == 250.0 and t["leverancier"] == "Iscar" and t["materiaal"] == "42CrMo4"
    assert t["parameters"] == {"Koelmiddeldruk": "40"}
    assert t["fotos"] == ["fotos/b.jpg"]
    assert t["is_benchmark"] is True          # benchmark blijft zoals hij was
    assert db.storage.remove.paden == ["fotos/a.jpg"]
    assert at.session_state["gt_melding"] == "Wijzigingen opgeslagen."


def test_wijzigen_zonder_gereedschap_geeft_melding():
    db = _db()
    at = _open(db)
    at.text_input(key="gt_w_gereedschap_type_5").set_value("")
    next(b for b in at.button if b.label == "Wijzigingen opslaan").click().run()
    assert "type gereedschap" in at.error[0].value
    assert db.tabellen["gereedschap_testen"][0]["gereedschap_type"] == "Wisselplaat"


def test_verwijderen_na_bevestiging():
    db = _db()
    at = _open(db)
    knop = next(b for b in at.button if b.key == "gt_w_weg_5")
    assert knop.disabled
    at.checkbox(key="gt_w_weg_zeker_5").check().run()
    next(b for b in at.button if b.key == "gt_w_weg_5").click().run()
    assert db.tabellen["gereedschap_testen"] == []
    assert db.storage.remove.paden == ["fotos/a.jpg", "fotos/b.jpg"]


def test_pdf_maken_en_mail_openen():
    db = _db()
    at = _open(db)
    assert not any(b.label == "PDF downloaden" for b in at.get("download_button"))
    next(b for b in at.button if b.key == "gt_pdf_maak_5").click().run()
    assert not at.exception
    assert at.session_state["gt_pdf_5"].startswith(b"%PDF")
    assert any(b.proto.label == "PDF downloaden" for b in at.get("download_button"))
    knop = at.get("link_button")[0]
    assert knop.proto.disabled                       # nog geen geldig adres
    at.text_input(key="gt_mail_5").set_value("verkoop@sandvik.com").run()
    knop = at.get("link_button")[0]
    assert not knop.proto.disabled
    assert knop.proto.url.startswith("mailto:verkoop@sandvik.com?subject=")
