"""Automatische import van de Calc WerkVB-export (voorbeelddata, verzonnen; geen echte database)."""
import datetime as dt
import os

import pytest

import auto_import as ai
from utils import assemblage

KOP = ('Status;Calculatienummer;Artikelnummer;Omschrijving;Geproduceerd;"Productie gereed";Klantnaam;'
       'Projectnummer;Productienummer;Leverdatum;Seriegrootte;"Tandwielset (TWS)";"5 kΩ"')
OPEN = '7;1;P.GW10;GW;0;05-01-2027;Klant;1;10/001;05-01-2027;5;"TWS 2,03";True'
KLAAR = "E;2;P.GW20;GW;4;21-12-2026;Klant;1;11/001;21-12-2026;4;;False"


@pytest.fixture
def bewaard(monkeypatch):
    class Datum(dt.date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 30)

    monkeypatch.setattr(ai.dt, "date", Datum)
    lijst = []
    monkeypatch.setattr(ai, "bewaar_gegevens", lambda sb, naam, data: lijst.append((naam, data)))
    return lijst


def test_herkend_en_bewaard(bewaard):
    tekst = "\r\n".join([KOP, OPEN, KLAAR])
    assert ai.herken_soort(tekst, "Bemet_Export_Calc_WerkVB.csv") == "assemblage"
    ai.IMPORTEURS["assemblage"](None, tekst)
    assert [naam for naam, _ in bewaard] == ["assemblage_afgehandeld", "assemblage"]
    assert bewaard[1][1][0]["pm_tws"] == "TWS 2,03 | 5 kΩ"


@pytest.mark.parametrize("regels", [[KOP], [KOP, OPEN]])
def test_leeg_of_onvolledig_vervangt_niets(bewaard, regels):
    with pytest.raises(ValueError):
        ai.importeer_assemblage(None, "\r\n".join(regels))
    assert bewaard == []


def test_alleen_nieuwste_csv(tmp_path):
    for tijd, naam in enumerate(["Calc_WerkVB_test.csv", "Calc_WerkVB.csv", "iets_anders.csv", "OI_INPRO.txt"], 1):
        (tmp_path / naam).write_text("x")
        os.utime(tmp_path / naam, (tijd, tijd))
    assert [p.name for p in ai.te_importeren(tmp_path)] == ["OI_INPRO.txt", "Calc_WerkVB.csv"]


@pytest.mark.parametrize("vandaag, verwacht", [
    (dt.date(2026, 12, 31), ["2026", "2027"]),
    (dt.date(2027, 1, 1), ["2026", "2027", "2028"]),
    (dt.date(2028, 6, 1), ["2027", "2028", "2029"]),
])
def test_jaren_schuiven_mee(vandaag, verwacht):
    regels = [OPEN.replace("2027", str(jaar)) for jaar in (2026, 2027, 2028, 2029, 2137)]
    orders = assemblage.lees_calculatie_csv("\r\n".join([KOP, *regels]), vandaag)
    assert [o["productie_gereed"][:4] for o in orders] == verwacht
