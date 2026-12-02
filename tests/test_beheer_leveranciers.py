# Tests voor het tabblad Leveranciers op de pagina Beheer
# (components/beheer_leveranciers.py en de functies in utils/gereedschap_opslag.py).
# Werkt met een nep-database (tests/nep_supabase.py), nooit met de echte Supabase.
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase, _Opslag


class _OpslagMetUpload(_Opslag):
    def __init__(self):
        self.geupload = []

    def upload(self, pad, inhoud, opties):
        self.geupload.append(pad)
        return {"path": pad}


def _db():
    db = NepSupabase({
        "leveranciers": [
            {"id": 1, "naam": "Tungaloy", "logo_pad": None},
            {"id": 2, "naam": "Sandvik", "logo_pad": "logos/sandvik.png"},
            {"id": 3, "naam": "sandvik coromant", "logo_pad": None},
            {"id": 4, "naam": "Iscar", "logo_pad": None},
        ],
        "gereedschap_testen": [
            {"id": 10, "leverancier": "Sandvik"},
            {"id": 11, "leverancier": "sandvik coromant"},
            {"id": 12, "leverancier": "sandvik coromant"},
            {"id": 13, "leverancier": "Tungaloy"},
        ],
    })
    db.storage = _OpslagMetUpload()
    return db


def _tab():
    from components.beheer_leveranciers import leveranciers_tab
    leveranciers_tab()


def _start(db):
    from utils import gereedschap_opslag as op
    op.laad_tests.clear()
    op.laad_leveranciers.clear()
    op.maak_link.clear()
    at = AppTest.from_function(_tab, default_timeout=30)
    at.session_state["supabase"] = db
    at.run()
    assert not at.exception
    return at


def _knop(at, key):
    return next(b for b in at.button if b.key == key)


def _namen(db, tabel="leveranciers"):
    return sorted(r.get("naam") or r.get("leverancier") for r in db.tabellen[tabel])


def test_lijst_toont_aantal_tests_en_logo():
    at = _start(_db())
    titels = [e.label for e in at.expander]
    assert "Sandvik (1 test)" in titels
    assert "sandvik coromant (2 tests) · geen logo" in titels
    assert "Iscar (0 tests) · geen logo" in titels


def test_naam_wijzigen_past_tests_aan():
    db = _db()
    at = _start(db)
    at.text_input(key="lev_naam_1").set_value("Tungaloy Europe").run()
    _knop(at, "lev_naam_knop_1").click().run()
    assert not at.exception
    assert "Tungaloy Europe" in _namen(db)
    assert db.tabellen["gereedschap_testen"][3]["leverancier"] == "Tungaloy Europe"
    assert "Tungaloy Europe" in at.success[0].value


def test_naam_die_al_bestaat_wordt_geweigerd():
    db = _db()
    at = _start(db)
    at.text_input(key="lev_naam_1").set_value("ISCAR").run()
    _knop(at, "lev_naam_knop_1").click().run()
    assert "Samenvoegen" in at.warning[0].value
    assert "ISCAR" not in _namen(db)


def test_samenvoegen_zet_tests_over_en_verwijdert_dubbele():
    db = _db()
    at = _start(db)
    at.selectbox(key="lev_samen_3").select_index(2).run()   # [None, Tungaloy, Sandvik, Iscar]
    assert _knop(at, "lev_samen_knop_3").disabled            # eerst bevestigen
    at.checkbox(key="lev_samen_zeker_3").check().run()
    _knop(at, "lev_samen_knop_3").click().run()
    assert not at.exception
    assert "sandvik coromant" not in _namen(db)
    assert _namen(db, "gereedschap_testen").count("Sandvik") == 3


def test_samenvoegen_neemt_logo_mee_als_doel_er_geen_heeft():
    db = _db()
    at = _start(db)
    # Sandvik (met logo) samenvoegen in "sandvik coromant" (zonder logo)
    at.selectbox(key="lev_samen_2").select_index(2).run()   # [None, Tungaloy, sandvik coromant, Iscar]
    at.checkbox(key="lev_samen_zeker_2").check().run()
    _knop(at, "lev_samen_knop_2").click().run()
    blijft = next(r for r in db.tabellen["leveranciers"] if r["id"] == 3)
    assert blijft["logo_pad"] == "logos/sandvik.png"


def test_verwijderen_alleen_zonder_tests():
    db = _db()
    at = _start(db)
    keys = [b.key for b in at.button]
    assert "lev_weg_knop_4" in keys          # Iscar: geen tests
    assert "lev_weg_knop_1" not in keys      # Tungaloy: heeft een test
    at.checkbox(key="lev_weg_zeker_4").check().run()
    _knop(at, "lev_weg_knop_4").click().run()
    assert "Iscar" not in _namen(db)


def test_verwijderen_met_tests_geeft_fout():
    import pytest
    from utils import gereedschap_opslag as op
    db = _db()
    _start(db)
    with pytest.raises(ValueError):
        op.verwijder_leverancier({"id": 1, "naam": "Tungaloy"}, db.tabellen["gereedschap_testen"])


def test_nieuwe_leverancier_toevoegen_niet_dubbel():
    db = _db()
    at = _start(db)
    at.text_input(key="lev_nieuw").set_value("Kennametal")
    at.button[0].click().run()
    assert "Kennametal" in _namen(db)
    at.text_input(key="lev_nieuw").set_value("iscar")
    at.button[0].click().run()
    assert _namen(db).count("Iscar") == 1 and "iscar" not in _namen(db)


def test_logo_uploaden(monkeypatch):
    db = _db()
    at = _start(db)
    assert _knop(at, "lev_logo_knop_4").disabled   # nog geen bestand gekozen
    # Uploaden zelf (AppTest kan geen bestand kiezen): rechtstreeks de opslagfunctie
    from types import SimpleNamespace
    from utils import gereedschap_opslag as op
    bestand = SimpleNamespace(name="iscar.png", type="image/png", getvalue=lambda: b"png")
    monkeypatch.setattr(op, "_sb", lambda: db)
    op.zet_logo(4, bestand)
    pad = next(r for r in db.tabellen["leveranciers"] if r["id"] == 4)["logo_pad"]
    assert pad.startswith("logos/") and pad.endswith(".png")
    assert db.storage.geupload == [pad]
