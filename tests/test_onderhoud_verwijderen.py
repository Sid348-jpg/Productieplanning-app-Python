# Controle van Wekelijks onderhoud verwijderen (utils/onderhoud_verwijderen.py en de pagina).
# Verzonnen voorbeelddata, nooit de echte database.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.onderhoud_verwijderen import controle_tekst, verwijder_controle

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "onderhoud.py")


class _Opslag:
    """Onthoudt welke foto's uit welke opslag verwijderd zijn."""

    def __init__(self):
        self.weg = []
        self.bucket = None

    def from_(self, bucket):
        self.bucket = bucket
        return self

    def remove(self, paden):
        self.weg.append((self.bucket, list(paden)))
        return []

    def create_signed_url(self, _pad, _tijd):
        return {"signedURL": "https://example.invalid/foto"}


def _db():
    db = NepSupabase({
        "onderhoud_controles": [
            {"id": 4, "week": "2026-W49", "bewerkingsplaats": "DR003", "machine": "Sprint 50",
             "status": "rood", "toelichting": "Test", "ingevuld_door": "Voorbeeld",
             "ingevuld_op": "2026-12-04T22:00:00+00:00", "storing_id": 8,
             "fotos": [{"naam": "a.png", "pad": "Sprint_50/2026-W49/a.png"}]},
            {"id": 5, "week": "2026-W49", "bewerkingsplaats": "VT003", "machine": "P60",
             "status": "groen", "ingevuld_door": "Voorbeeld",
             "ingevuld_op": "2026-12-03T07:00:00+00:00", "storing_id": None, "fotos": []},
        ],
        "storingen": [
            {"id": 8, "bewerkingsplaats": "DR003", "status": "Open",
             "fotos": [{"naam": "b.png", "pad": "DR003/b.png"}]},
            {"id": 9, "bewerkingsplaats": "FR003", "status": "Open", "fotos": []},
        ],
        "order_starts": [
            {"id": 1, "productieordernr": "900001", "machine": "DR003", "gestopt_door_storing": "8"},
        ],
        "onderhoud_verantwoordelijken": [],
    })
    db.storage = _Opslag()
    return db


def test_verwijdert_controle_storing_en_alle_fotos():
    db = _db()
    gelukt, waarschuwingen = verwijder_controle(db, db.tabellen["onderhoud_controles"][0])
    assert gelukt
    assert [c["id"] for c in db.tabellen["onderhoud_controles"]] == [5]
    assert [s["id"] for s in db.tabellen["storingen"]] == [9]  # alleen storing 8 weg
    assert ("onderhoudsfotos", ["Sprint_50/2026-W49/a.png"]) in db.storage.weg
    assert ("storingsfotos", ["DR003/b.png"]) in db.storage.weg
    # De gestopte order wordt genoemd, niet automatisch gestart
    assert any("900001" in w and "Gestopt" in w for w in waarschuwingen)
    assert db.tabellen["order_starts"][0]["gestopt_door_storing"] == "8"


def test_groene_controle_zonder_storing():
    db = _db()
    gelukt, waarschuwingen = verwijder_controle(db, db.tabellen["onderhoud_controles"][1])
    assert gelukt and waarschuwingen == []
    assert len(db.tabellen["storingen"]) == 2
    assert db.storage.weg == []


def test_zonder_recht_wordt_niets_verwijderd():
    db = _db()

    class _Geweigerd:
        data = []

    oud_table = db.table

    def table(naam):
        vraag = oud_table(naam)
        if naam == "onderhoud_controles":
            vraag.delete = lambda: type("Q", (), {"eq": lambda *_: type(
                "E", (), {"execute": lambda *_: _Geweigerd()})()})()
        return vraag

    db.table = table
    gelukt, waarschuwingen = verwijder_controle(db, db.tabellen["onderhoud_controles"][0])
    assert not gelukt and "beheerder" in waarschuwingen[0]
    assert len(db.tabellen["storingen"]) == 2 and db.storage.weg == []


def test_controle_tekst():
    tekst = controle_tekst({"week": "2026-W49", "machine": "Sprint 50", "status": "rood",
                            "ingevuld_door": "Voorbeeld", "ingevuld_op": "x"}, lambda _t: "04-12-2026 23:00")
    assert tekst == "2026-W49 · Sprint 50 · rood · Voorbeeld 04-12-2026 23:00"


def _start(db, beheerder):
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = beheerder
    return at.run()


def _knoppen(at):
    return [b.label for b in at.button]


def test_knoppen_bovenaan_en_alleen_beheerder_ziet_verwijderen():
    at = _start(_db(), beheerder=False)
    assert not at.exception
    assert "Verantwoordelijken" in _knoppen(at) and "Ingevulde controles" in _knoppen(at)
    assert "Controle verwijderen" not in _knoppen(at)
    assert not at.expander  # geen uitklapvakken meer onderaan
    at = _start(_db(), beheerder=True)
    assert "Controle verwijderen" in _knoppen(at)
    # De knoppen staan bovenaan: vóór de knoppen van de machinekaartjes
    assert _knoppen(at).index("Controle verwijderen") < _knoppen(at).index("Afvinklijst")


def test_beheerder_verwijdert_via_venster():
    db = _db()
    at = _start(db, beheerder=True)
    at.button(key="knop_onderhoud_verwijderen").click().run()
    assert not at.exception, at.exception
    at.selectbox(key="wd_keuze").set_value(db.tabellen["onderhoud_controles"][0]).run()
    assert at.button(key="wd_knop").disabled  # eerst bevestigen
    at.checkbox(key="wd_zeker").check().run()
    at.button(key="wd_knop").click().run()
    assert not at.exception, at.exception
    assert [c["id"] for c in db.tabellen["onderhoud_controles"]] == [5]
    assert [s["id"] for s in db.tabellen["storingen"]] == [9]
    assert any("is verwijderd" in s.value for s in at.success)
    assert any("900001" in w.value for w in at.warning)


def test_verantwoordelijken_en_geschiedenis_in_venster():
    db = _db()
    at = _start(db, beheerder=False)
    at.button(key="knop_onderhoud_geschiedenis").click().run()
    assert not at.exception, at.exception
    assert len(at.dataframe) == 1
    at = _start(db, beheerder=False)
    at.button(key="knop_onderhoud_verantwoordelijken").click().run()
    assert not at.exception, at.exception
    assert at.button(key="wv_opslaan")
