# Onthouden gegevens: versieteller en de orderhistorie in één keer ophalen.
# Alleen voorbeeldgegevens, nooit de echte database.
import streamlit as st

from utils import opslag, pce, status


class _Vraag:
    def __init__(self, db):
        self.db, self.van = db, 0

    def select(self, *_a, **_k):
        return self

    def order(self, *_a, **_k):
        return self

    def range(self, van, tot):
        self.van, self.tot = van, tot
        return self

    def execute(self):
        self.db.vragen += 1
        if self.db.fout:
            raise RuntimeError("geen verbinding")

        class A:
            data = self.db.rijen[self.van:self.tot + 1]
        return A()


class _NepDb:
    def __init__(self, rijen, fout=False):
        self.rijen, self.fout, self.vragen = rijen, fout, 0

    def table(self, naam):
        assert naam == "orderhistorie"
        return _Vraag(self)


def _voorbeeld_rijen(aantal):
    """Verzonnen orders: elke order heeft beide datums."""
    return [
        {
            "productienummer": f"VB{i}/001",
            "inproductiedatum": "02-03-2026",
            "productie_gereed": "20-03-2026",
        }
        for i in range(aantal)
    ]


def test_versie_gaat_omhoog_na_opslaan():
    begin = opslag.data_versie()
    opslag.nieuwe_versie()
    assert opslag.data_versie() == begin + 1


def test_wis_cache_en_wis_status_cache_verhogen_versie(monkeypatch):
    begin = opslag.data_versie()
    opslag.wis_cache()
    status.wis_status_cache()
    assert opslag.data_versie() == begin + 2


def test_orderhistorie_een_keer_ophalen_voor_beide_datums(monkeypatch):
    db = _NepDb(_voorbeeld_rijen(2500))  # 3 stukken van 1000
    monkeypatch.setitem(st.session_state, "supabase", db)
    inproductie = pce.inproductiedatums()
    gereed = pce.productie_gereed_datums()
    assert db.vragen == 3  # niet 6: beide datums komen uit dezelfde ophaalronde
    assert inproductie["VB2499/001"] == inproductie["VB2499"]  # ook onder het basisnummer
    assert len(gereed) == 5000
    assert gereed["VB0"] > inproductie["VB0"]


def test_na_wijziging_opnieuw_ophalen(monkeypatch):
    db = _NepDb(_voorbeeld_rijen(10))
    monkeypatch.setitem(st.session_state, "supabase", db)
    pce.inproductiedatums()
    pce.inproductiedatums()
    assert db.vragen == 1  # onthouden
    opslag.nieuwe_versie()
    pce.inproductiedatums()
    assert db.vragen == 2  # na een wijziging in de app opnieuw opgehaald


def test_fout_wordt_niet_onthouden(monkeypatch):
    db = _NepDb(_voorbeeld_rijen(10), fout=True)
    monkeypatch.setitem(st.session_state, "supabase", db)
    assert pce.productie_gereed_datums() == {}
    db.fout = False
    assert len(pce.productie_gereed_datums()) == 20  # volgende keer wel gelukt
