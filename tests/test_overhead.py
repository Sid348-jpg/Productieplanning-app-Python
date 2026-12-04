# Tests voor de overhead-calculator (verzonnen voorbeeldcijfers, geen echte bedragen).
import pytest

from utils.overhead import (
    STANDAARD_AFDELINGEN,
    STANDAARD_KOSTEN,
    ZONDER_AFDELING,
    afdelingen_overzicht,
    bereken_overhead,
    standaard_overhead,
    verdeling_van,
)

# Verzonnen medewerker: € 3.000 × 13 = 39.000; geen ploeg; vakantiegeld 8% = 3.120;
# werkgeverslasten 30% van 42.120 = 12.636 -> totaal 54.756
MEDEWERKER = {"naam": "Kantoor 1", "afdeling": "Kantoor", "salaris_4_weken": 3000,
              "vakantiegeld_procent": 8, "werkgeverslasten_procent": 30}


def test_verdeling_standaard_machine():
    assert verdeling_van("materiaal") == "materiaal"
    assert verdeling_van("iets anders") == "machine"
    assert verdeling_van(None) == "machine"


def test_standaard_overhead_heeft_lege_bedragen():
    leeg = standaard_overhead()
    assert len(leeg["kosten"]) == len(STANDAARD_KOSTEN)
    assert len(leeg["afdelingen"]) == len(STANDAARD_AFDELINGEN)
    assert all(k["bedrag_per_jaar"] is None for k in leeg["kosten"])
    assert bereken_overhead(leeg)["totaal"] == 0


def test_kostenposten_per_verdeling():
    uitkomst = bereken_overhead({
        "kosten": [
            {"categorie": "IT", "post": "ERP", "bedrag_per_jaar": 10000, "verdeling": "machine"},
            {"categorie": "IT", "post": "Hardware", "bedrag_per_jaar": 5000, "verdeling": "machine"},
            {"categorie": "Magazijn", "post": "Stellingen", "bedrag_per_jaar": 2000,
             "verdeling": "materiaal"},
            {"categorie": "Leeg", "post": "Niets", "bedrag_per_jaar": None, "verdeling": "machine"},
        ],
        "materiaal_per_jaar": 100000,
    })
    assert uitkomst["machine"] == 15000
    assert uitkomst["materiaal"] == 2000
    assert uitkomst["totaal"] == 17000
    assert uitkomst["materiaal_opslag_procent"] == pytest.approx(2.0)
    # Lege bedragen komen niet in de tabel per categorie; grootste eerst
    assert [r["categorie"] for r in uitkomst["per_categorie"]] == ["IT", "Magazijn"]


def test_geen_materiaalwaarde_geen_opslag():
    uitkomst = bereken_overhead({"kosten": [
        {"post": "Inkoop", "bedrag_per_jaar": 2000, "verdeling": "materiaal"}]})
    assert uitkomst["materiaal_opslag_procent"] is None


def test_afdeling_bedrag_en_medewerkers_tellen_allebei():
    regels = afdelingen_overzicht(
        [{"afdeling": "Kantoor", "bedrag_per_jaar": 1000, "verdeling": "machine"}],
        [MEDEWERKER],
    )
    assert len(regels) == 1
    assert regels[0]["aantal"] == 1
    assert regels[0]["loonkosten"] == pytest.approx(54756)
    assert regels[0]["totaal"] == pytest.approx(55756)
    assert regels[0]["beide"] is True


def test_onbekende_afdeling_naar_zonder_afdeling():
    regels = afdelingen_overzicht([], [{**MEDEWERKER, "afdeling": "Bestaat niet"}])
    assert regels[0]["afdeling"] == ZONDER_AFDELING
    assert regels[0]["verdeling"] == "machine"


def test_personeel_volgt_verdeling_van_afdeling():
    uitkomst = bereken_overhead({
        "afdelingen": [
            {"afdeling": "Kantoor", "bedrag_per_jaar": None, "verdeling": "machine"},
            {"afdeling": "Inkoop", "bedrag_per_jaar": 40000, "verdeling": "materiaal"},
        ],
        "medewerkers": [MEDEWERKER],
    })
    assert uitkomst["machine"] == pytest.approx(54756)
    assert uitkomst["materiaal"] == pytest.approx(40000)
    assert uitkomst["personeel"] == pytest.approx(94756)
    categorie = uitkomst["per_categorie"][0]
    assert categorie["categorie"] == "Indirect personeel"
    assert categorie["totaal"] == pytest.approx(94756)
