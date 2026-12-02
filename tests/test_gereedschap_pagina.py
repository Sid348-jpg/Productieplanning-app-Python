# Rooktest voor de pagina Gereedschap testen (paginas/gereedschap.py):
# proeftest invullen, berekening, benchmark kiezen, opslaan, score in Overzicht.
# Werkt met een nep-database (tests/nep_supabase.py), nooit met de echte Supabase.
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase, _Antwoord, _Opslag

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "gereedschap.py")


class _OpslagMetUpload(_Opslag):
    def __init__(self):
        self.geupload = []

    def upload(self, pad, inhoud, opties):
        self.geupload.append(pad)
        return {"path": pad}


class _NepAuth:
    def get_user(self):
        return SimpleNamespace(user=SimpleNamespace(email="operator@example.invalid"))


class _NepGereedschapDb(NepSupabase):
    """Nep-database met de functie gereedschap_benchmark_instellen
    (zie sql/2026-12-gereedschap-benchmark.sql)."""

    def __init__(self):
        super().__init__({"gereedschap_testen": [], "gereedschap_parameters": [],
                          "leveranciers": []})
        self.storage = _OpslagMetUpload()
        self.auth = _NepAuth()

    def rpc(self, naam, p):
        assert naam == "gereedschap_benchmark_instellen"
        assert p.get("p_benchmark_id") != p["p_test_id"]
        for rij in self.tabellen["gereedschap_testen"]:
            if str(rij["id"]) == p["p_test_id"]:
                if p.get("p_is_benchmark") is not None:
                    rij["is_benchmark"] = p["p_is_benchmark"]
                if p.get("p_benchmark_wissen"):
                    rij["benchmark_id"] = None
                elif p.get("p_benchmark_id") is not None:
                    rij["benchmark_id"] = int(p["p_benchmark_id"])
        return SimpleNamespace(execute=lambda: _Antwoord(None))


def _start(db):
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = False  # iedereen mag een benchmark kiezen
    at.run()
    assert not at.exception
    return at


def _vul_draaien_in(at, nr, leverancier, vc, standtijd, prijs):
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
    at.run()
    assert not at.exception


def _metric(at, label):
    return next(m for m in at.metric if m.label == label)


def _klik_opslaan(at):
    next(b for b in at.button if b.label == "Test opslaan").click().run()
    assert not at.exception
    at.run()  # zoals in de browser: pagina opnieuw met de nieuwe gegevens


def _sla_benchmark_op(at, nr=0):
    _vul_draaien_in(at, nr, "Sandvik", 220.0, 120.0, 12.0)
    at.checkbox(key=f"gt_benchmark_{nr}").check().run()
    _klik_opslaan(at)


def test_benchmark_opslaan_en_vergelijken():
    db = _NepGereedschapDb()
    at = _start(db)

    # 1. Benchmark: huidig gereedschap (door een gewone gebruiker)
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    assert _metric(at, "Bewerkingstijd").value == "20,6 sec"
    assert _metric(at, "Spaanvolume Q").value == "110,0 cm³/min"
    assert _metric(at, "Volume per stuk").value == "37,7 cm³"
    assert _metric(at, "Totaal volume per snijkant").value == "4.524 cm³"
    assert _metric(at, "Kosten per stuk").value == "0,025 €"
    at.checkbox(key="gt_benchmark_0").check().run()
    _klik_opslaan(at)

    testen = db.tabellen["gereedschap_testen"]
    assert len(testen) == 1 and testen[0]["is_benchmark"] is True
    assert testen[0]["benchmark_id"] is None
    assert testen[0]["ingevoerd_door"] == "operator@example.invalid"
    assert [l["naam"] for l in db.tabellen["leveranciers"]] == ["Sandvik"]
    assert at.number_input(key="gt_vc_1").value is None  # formulier leeg

    # 2. Proeftest: benchmark kiezen, verschil zien, opslaan met verwijzing
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    assert not _metric(at, "Bewerkingstijd").delta  # nog niets gekozen
    vergelijk = at.selectbox(key="gt_vergelijk_1")
    assert list(vergelijk.options) == ["Geen benchmark", "Sandvik - Wisselplaat (ART-1, " +
                                       testen[0]["datum"] + ")"]
    vergelijk.set_value(testen[0]).run()
    # 15 / 4 / 150 = 0,025: zelfde kosten per stuk, tijd 12% korter
    assert _metric(at, "Kosten per stuk").delta == "+0% t.o.v. benchmark"
    assert _metric(at, "Bewerkingstijd").delta == "-12% t.o.v. benchmark"
    _klik_opslaan(at)

    testen = db.tabellen["gereedschap_testen"]
    assert len(testen) == 2
    assert testen[1]["is_benchmark"] is False
    assert testen[1]["benchmark_id"] == testen[0]["id"]

    # 3. Overzicht: score t.o.v. de benchmark
    df = at.dataframe[0].value
    proef = df[df["Leverancier"] == "Iscar"].iloc[0]
    assert proef["Standtijd t.o.v. BM"] == "+25%"     # 150 vs 120 stuks
    assert proef["Kosten/stuk t.o.v. BM"] == "+0%"
    assert proef["Tijd t.o.v. BM"] == "-12%"
    assert proef["Q t.o.v. BM"] == "+14%"             # 125 vs 110
    assert proef["Vergeleken met"].startswith("Sandvik")
    bench = df[df["Leverancier"] == "Sandvik"].iloc[0]
    assert bench["Benchmark"] == "✓" and bench["Vergeleken met"] == ""


def test_meerdere_benchmarks_naast_elkaar():
    db = _NepGereedschapDb()
    at = _start(db)
    _sla_benchmark_op(at, 0)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    at.checkbox(key="gt_benchmark_1").check().run()
    # Een benchmark zelf wordt niet met een andere benchmark vergeleken
    assert not [s for s in at.selectbox if s.key == "gt_vergelijk_1"]
    _klik_opslaan(at)
    assert [t["is_benchmark"] for t in db.tabellen["gereedschap_testen"]] == [True, True]
    # Beide staan in de keuzelijst bij een nieuwe test
    assert len(at.selectbox(key="gt_vergelijk_2").options) == 3  # geen + 2


def test_benchmark_kiezen_in_overzicht():
    db = _NepGereedschapDb()
    at = _start(db)
    # Twee gewone tests, nog geen benchmark
    _vul_draaien_in(at, 0, "Sandvik", 220.0, 120.0, 12.0)
    _klik_opslaan(at)
    _vul_draaien_in(at, 1, "Iscar", 250.0, 150.0, 15.0)
    _klik_opslaan(at)
    sandvik, iscar = db.tabellen["gereedschap_testen"]

    # Regel Sandvik aanklikken (nieuwste eerst; de nep-database sorteert niet,
    # dus volgorde = volgorde van opslaan) en benchmark maken
    at.session_state["gt_overzicht"] = {"selection": {"rows": [0], "columns": []}}
    at.run()
    at.toggle(key=f"gt_ov_bm_{sandvik['id']}").set_value(True).run()
    assert not at.exception
    assert sandvik["is_benchmark"] is True

    # Regel Iscar aanklikken en vergelijken met Sandvik
    at.session_state["gt_overzicht"] = {"selection": {"rows": [1], "columns": []}}
    at.run()
    keuze = at.selectbox(key=f"gt_ov_vergelijk_{iscar['id']}")
    assert len(keuze.options) == 2  # geen + Sandvik, niet zichzelf
    keuze.set_value(sandvik).run()
    assert not at.exception
    assert iscar["benchmark_id"] == sandvik["id"]
    df = at.dataframe[0].value
    assert df[df["Leverancier"] == "Iscar"].iloc[0]["Tijd t.o.v. BM"] == "-12%"

    # Weer op "geen benchmark" zetten
    at.selectbox(key=f"gt_ov_vergelijk_{iscar['id']}").select_index(0).run()  # "Geen benchmark"
    assert iscar["benchmark_id"] is None


def test_opslaan_zonder_leverancier_geeft_melding():
    db = _NepGereedschapDb()
    at = _start(db)
    next(b for b in at.button if b.label == "Test opslaan").click().run()
    assert any("leverancier" in e.value for e in at.error)
    assert db.tabellen["gereedschap_testen"] == []


def test_frezen_en_vertanden_laden():
    at = _start(_NepGereedschapDb())
    for bewerking in ("Frezen", "Vertanden"):
        at.selectbox(key="gt_bewerking_0").set_value(bewerking).run()
        assert not at.exception


def test_fotos_uploaden_naar_map_fotos():
    # st.file_uploader is niet te bedienen in AppTest; daarom de uploadfunctie zelf.
    import streamlit as st
    from utils import gereedschap_opslag as op

    db = _NepGereedschapDb()
    st.session_state.supabase = db
    foto = SimpleNamespace(name="Plaat.JPG", type="image/jpeg", getvalue=lambda: b"x")
    zonder_naam = SimpleNamespace(name="camera", type=None, getvalue=lambda: b"y")
    paden = op.upload_fotos([foto, None, zonder_naam])
    assert len(paden) == 2
    assert paden[0].startswith("fotos/") and paden[0].endswith(".jpg")
    assert paden[1].endswith(".jpg")  # camerafoto zonder extensie krijgt .jpg
    assert db.storage.geupload == paden
