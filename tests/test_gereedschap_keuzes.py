# Tests voor de keuzelijsten van Gereedschap testen (utils/gereedschap_keuzes.py).
from utils import gereedschap_keuzes as kz


def test_machines_draaien():
    machines = kz.machines_voor("Draaien")
    assert ("Sprint 65-2", "DR0042") in machines
    assert ("Sprint 65-3", "DR0042") in machines
    assert ("Sprint 65-1", "DR004") in machines
    # DR0042 zelf ("Sprint 65-2/3") staat er niet als machine in
    assert not [m for m, _ in machines if "/" in m]


def test_machines_frezen_en_vertanden():
    assert {p for _, p in kz.machines_voor("Frezen")} == {"FR003", "FR004", "FR006", "FR007", "FR008"}
    assert ("P200", "VT002") in kz.machines_voor("Vertanden")
    assert kz.machines_voor("Onbekend") == []


def test_alleen_f_artikelen():
    voorraad = [
        {"artikelnummer": "F.2000", "omschrijving": "As"},
        {"artikelnummer": " F.1000 ", "omschrijving": "Tandwiel"},
        {"artikelnummer": "P.1", "omschrijving": "Plaat"},
        {"artikelnummer": "SP.3", "omschrijving": "Spie"},
        {"artikelnummer": "", "omschrijving": "Leeg"},
    ]
    assert kz.f_artikelen(voorraad) == {"F.1000": "Tandwiel", "F.2000": "As"}
    assert kz.f_artikelen(None) == {}
