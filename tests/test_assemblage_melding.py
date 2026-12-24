import datetime as dt

import pytest

from utils import assemblage_melding as am

pytestmark = pytest.mark.usefixtures("ntfy_aan")

GEHEIM = {am.NTFY_KANAAL: "test-kanaal"}
MAANDAG = dt.datetime(2026, 1, 5, 8, 30)


class Vraag:
    def __init__(self, rijen):
        self.rijen = rijen

    def select(self, *_a):
        return self

    eq = order = select

    def range(self, van, tot):
        self.rijen = self.rijen[van:tot + 1]
        return self

    def execute(self):
        return type("Antwoord", (), {"data": self.rijen})


class Nep:
    def __init__(self, vinkjes):
        orders = [{"productienummer": "1", "artikelnummer": "P.GW1", "klant": "Voorbeeld BV"}]
        self.tabellen = {"assemblage_status": vinkjes, "gegevens": [{"data": orders}]}

    def table(self, naam):
        return Vraag(self.tabellen[naam])


def vink(nummer, artikel="P.GW1"):
    return {"productienummer": str(nummer), "artikelnummer": artikel}


def test_meldmoment():
    dagen = [am.meldmoment(MAANDAG + dt.timedelta(days=d)) for d in range(7)]
    assert dagen == [True, True, False, True, False, False, False]
    assert not am.meldmoment(MAANDAG.replace(hour=7))


def test_alleen_nieuwe_orders_eén_keer(monkeypatch):
    verstuurd = []
    monkeypatch.setattr(am, "verstuur_melding", lambda _i, titel, tekst, *_a: verstuurd.append((titel, tekst)))
    nep = Nep([vink(1), vink(2, "P.THG40.L1")])

    aantal, gemeld = am.stuur_klaar_melding(nep, GEHEIM, MAANDAG, set())
    assert aantal == 2
    assert verstuurd == [("Assemblage: 2 orders klaar",
                          "GW · order 1 · P.GW1 · Voorbeeld BV\nTHG · order 2 · P.THG40.L1")]
    assert am.stuur_klaar_melding(nep, GEHEIM, MAANDAG, gemeld) == (0, None)
    assert len(verstuurd) == 1


def test_woensdag_niets_en_meer_dan_1000(monkeypatch):
    monkeypatch.setattr(am, "verstuur_melding", lambda *_a: None)
    nep = Nep([vink(n) for n in range(1500)])
    assert am.stuur_klaar_melding(nep, GEHEIM, MAANDAG + dt.timedelta(days=2), set()) == (0, None)
    assert am.stuur_klaar_melding(nep, GEHEIM, MAANDAG, set())[0] == 1500
