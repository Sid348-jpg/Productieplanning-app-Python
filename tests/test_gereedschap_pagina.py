# Rooktest voor de pagina Gereedschap testen (paginas/gereedschap.py):
# proeftest invullen, berekening, opslaan met benchmark, zichtbaar in Overzicht.
# Werkt met een nep-database (tests/nep_supabase.py), nooit met de echte Supabase.
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase, _Opslag

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "gereedschap.py")


class _OpslagMetUpload(_Opslag):
    def __init__(self):
        self.geupload = []

    def upload(self, pad, inhoud, opties):
        self.geupload.append(pad)
        return {"path": pad}


class _NepAuth:
    def get_user(self):
        return SimpleNamespace(user=SimpleNamespace(email="beheerder@example.invalid"))


def _db():
    db = NepSupabase({"gereedschap_testen": [], "gereedschap_parameters": [],
                      "leveranciers": []})
    db.storage = _OpslagMetUpload()
    db.auth = _NepAuth()
    return db


def _start(db, beheerder=True):
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = beheerder
    at.run()
    assert not at.exception
    return at


def _vul_draaien_in(at, nr, leverancier, vc, standtijd, prijs, benchmark=False):
    at.selectbox(key=f"gt_leverancier_{nr}").set_value("+ Nieuw...").run()
    at.text_input(key=f"gt_leverancier_nieuw_{nr}").set_value(leverancier)
    at.selectbox(key=f"gt_type_{nr}").set_value("Wisselplaat")
    at.text_input(key=f"gt_artikel_{nr}").set_value("ART-1")
    at.number_input(key=f"gt_vc_{nr}").set_value(vc)
    at.number_input(key=f"gt_voeding_f_{nr}").set_value(0.25)
    at.number_input(key=f"gt_snedediepte_ap_{nr}").set_value(2.0)
    at.number_input(key=f"gt_diameter_{nr}").set_value(60.0)
    at.number_input(key=f"gt_snijlengte_{nr}").set_value(100.0)
    at.number_input(key=f"gt_standtijd_{nr}").set_value(standtijd)
    at.number_input(key=f"gt_snijkanten_{nr}").set_value(4)
    at.number_input(key=f"gt_prijs_{nr}").set_value(prijs)
    if benchmark:
        at.checkbox(key=f"gt_benchmark_{nr}").check()
    at.run()
    assert not at.exception


def _metric(at, label):
    return next(m for m in at.metric if m.label == label)


def _klik_opslaan(at):
    next(b for b in at.button if b.label == "Test opslaan").click().run()
    assert not at.exception


def test_proeftest_berekenen_opslaan_en_benchmark():
    db = _db()
    at = _start(db)

    # 1. Benchmark: huidig gereedschap
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0, benchmark=True)
    assert _metric(at, "Bewerkingstijd").value == "20,6 sec"
    assert _metric(at, "Spaanvolume Q").value == "110,0 cm³/min"
    assert _metric(at, "Volume per stuk").value == "37,7 cm³"
    assert _metric(at, "Totaal volume per snijkant").value == "4.524 cm³"
    assert _metric(at, "Kosten per stuk").value == "0,025 €"
    _klik_opslaan(at)

    testen = db.tabellen["gereedschap_testen"]
    assert len(testen) == 1 and testen[0]["is_benchmark"] is True
    assert testen[0]["ingevoerd_door"] == "beheerder@example.invalid"
    assert testen[0]["artikelnummer"] == "ART-1"
    assert [l["naam"] for l in db.tabellen["leveranciers"]] == ["Sandvik"]
    assert any(s.value == "Test opgeslagen." for s in at.success)

    # Formulier is leeg na opslaan (nieuwe sleutels)
    assert at.number_input(key="gt_vc_1").value is None

    # 2. Proeftest van een andere leverancier, vergeleken met de benchmark
    at.run()  # cache van laad_tests is geleegd; pagina leest de benchmark opnieuw
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    # 15 / 4 / 150 = 0,025: zelfde kosten per stuk, tijd 12% korter
    assert _metric(at, "Kosten per stuk").delta == "+0% t.o.v. benchmark"
    assert _metric(at, "Bewerkingstijd").delta == "-12% t.o.v. benchmark"
    _klik_opslaan(at)

    testen = db.tabellen["gereedschap_testen"]
    assert len(testen) == 2
    assert [t["is_benchmark"] for t in testen] == [True, False]

    # 3. Overzicht toont beide tests, de benchmark met een vinkje
    overzicht = at.dataframe[0].value
    assert len(overzicht) == 2
    assert sorted(overzicht["Benchmark"]) == ["", "✓"]
    assert set(overzicht["Leverancier"]) == {"Sandvik", "Iscar"}


def test_nieuwe_benchmark_zet_oude_uit():
    db = _db()
    at = _start(db)
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0, benchmark=True)
    _klik_opslaan(at)
    at.run()
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0, benchmark=True)
    _klik_opslaan(at)
    assert [t["is_benchmark"] for t in db.tabellen["gereedschap_testen"]] == [False, True]


def test_geen_benchmark_keuze_voor_gewone_gebruiker():
    at = _start(_db(), beheerder=False)
    assert not [c for c in at.checkbox if c.key == "gt_benchmark_0"]


def test_opslaan_zonder_leverancier_geeft_melding():
    db = _db()
    at = _start(db)
    _klik_opslaan(at)
    assert any("leverancier" in e.value for e in at.error)
    assert db.tabellen["gereedschap_testen"] == []


def test_frezen_en_vertanden_laden():
    at = _start(_db())
    for bewerking in ("Frezen", "Vertanden"):
        at.selectbox(key="gt_bewerking_0").set_value(bewerking).run()
        assert not at.exception


def test_fotos_uploaden_naar_map_fotos():
    # st.file_uploader is niet te bedienen in AppTest; daarom de uploadfunctie zelf.
    import streamlit as st
    from utils import gereedschap_opslag as op

    db = _db()
    st.session_state.supabase = db
    foto = SimpleNamespace(name="Plaat.JPG", type="image/jpeg", getvalue=lambda: b"x")
    zonder_naam = SimpleNamespace(name="camera", type=None, getvalue=lambda: b"y")
    paden = op.upload_fotos([foto, None, zonder_naam])
    assert len(paden) == 2
    assert paden[0].startswith("fotos/") and paden[0].endswith(".jpg")
    assert paden[1].endswith(".jpg")  # camerafoto zonder extensie krijgt .jpg
    assert db.storage.geupload == paden
