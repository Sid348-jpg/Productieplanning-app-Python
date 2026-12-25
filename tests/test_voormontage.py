# Voormontage: regels (utils/voormontage.py) en de pagina, met voorbeeldgegevens.
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import voormontage as vm

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "voormontage.py")


def product(voorraad=10, minimum=8, melding=True, artikel="VB.1", actief=True):
    return {"artikelnummer": artikel, "omschrijving": "Voorbeeld", "minimum": minimum, "melding": melding,
            "actief": actief, "voorraad": voorraad, "laatste_productiedatum": None}


def test_boeken():
    assert vm.mutatie_aantal(vm.GEBOUWD, 5, 3) == 5
    assert vm.mutatie_aantal(vm.GEBRUIKT, 3, 3) == -3
    assert vm.mutatie_aantal(vm.TELLING, 2, 5) == -3
    for soort, aantal in ((vm.GEBRUIKT, 4), (vm.GEBOUWD, 0), (vm.TELLING, -1)):
        with pytest.raises(ValueError):
            vm.mutatie_aantal(soort, aantal, 3)


def test_melding_alleen_bij_zakken_onder_minimum():
    assert vm.melding_nodig(product(8), 7)
    assert not vm.melding_nodig(product(9), 8)  # precies op het minimum is genoeg
    assert not vm.melding_nodig(product(7), 6)  # stond er al onder
    assert not vm.melding_nodig(product(8, melding=False), 7)
    assert not vm.melding_nodig(product(1, minimum=0), 0)


def test_melding_versturen(ntfy_aan, monkeypatch):
    verstuurd = []
    monkeypatch.setattr(vm, "verstuur_melding", lambda *a: verstuurd.append(a))
    assert not vm.stuur_melding({}, product(), 7)
    assert vm.stuur_melding({vm.NTFY_KANAAL: "voorbeeld-kanaal"}, product(), 7)
    assert "VB.1" in verstuurd[0][1] and "minimum 8" in verstuurd[0][2]


def test_gebouwd_per_week():
    mutaties = [
        {"artikelnummer": "VB.1", "soort": vm.GEBOUWD, "aantal": 4, "productiedatum": "2026-01-05", "op": None},
        {"artikelnummer": "VB.1", "soort": vm.GEBOUWD, "aantal": 2, "productiedatum": None,
         "op": "2026-01-06T10:00:00+00:00"},
        {"artikelnummer": "VB.1", "soort": vm.GEBRUIKT, "aantal": -1, "op": "2026-01-06T10:00:00+00:00"},
    ]
    assert vm.gebouwd_per_week(mutaties) == (["wk 2"], [{"Artikelnummer": "VB.1", "wk 2": 6}])


def pagina(mag_boeken, tabellen):
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = NepSupabase(tabellen)
    at.session_state["mag_assemblage"] = mag_boeken
    at.session_state["gebruiker"] = "collega@voorbeeld.nl"
    return at.run()


def test_pagina_meekijken():
    at = pagina(False, {"voormontage_voorraad": [product()]})
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Voorraad", "Historie"]
    assert not at.button


def test_boeken_via_venster():
    db = {"voormontage_voorraad": [product()]}
    at = pagina(True, db)
    assert [t.label for t in at.tabs] == ["Voorraad", "Historie", "Artikelen"]
    at.button(key="vm_boek_VB.1").click().run()
    at.number_input(key="vm_aantal").set_value(3)
    at.button(key="vm_boek_VB.1").click()  # in de test moet het venster opnieuw geopend worden
    at.button(key="vm_opslaan").click().run()
    assert not at.exception
    boeking = db["voormontage_mutaties"][0]
    assert (boeking["artikelnummer"], boeking["aantal"], boeking["soort"]) == ("VB.1", 3, vm.GEBOUWD)
