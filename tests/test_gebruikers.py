# Pagina's toewijzen aan gebruikers (utils/menu.py, utils/gebruikers.py, utils/toegang.py).
from utils.gebruikers import schone_paginas, schoon_email
from utils.menu import menu_indeling, toewijsbare_paginas
from utils.toegang import kies_startpagina


def test_beheerder_zonder_beperking_ziet_alles():
    assert "Beheer" in menu_indeling(True, True, True, None)


def test_niets_toegewezen_geeft_leeg_menu():
    assert menu_indeling(False, False, False, []) == {}


def test_alleen_toegewezen_paginas_en_geen_lege_kopjes():
    indeling = menu_indeling(False, False, False, ["paginas/planning.py", "paginas/voorraad.py"])
    assert indeling == {"Verspaning": ["paginas/planning.py"], "Logistiek": ["paginas/voorraad.py"]}


def test_finance_toegewezen_maar_geen_finance_toegang():
    assert menu_indeling(False, False, False, ["paginas/finance_uurtarief.py"]) == {}
    assert "Finance" in menu_indeling(False, True, False, ["paginas/finance_uurtarief.py"])


def test_beheer_is_niet_toe_te_wijzen():
    assert "paginas/beheer.py" not in toewijsbare_paginas()
    assert schone_paginas(["paginas/beheer.py", "paginas/orders.py", "bestaat/niet.py"]) == ["paginas/orders.py"]


def test_email_schoon():
    assert schoon_email("  Naam@Voorbeeld.NL ") == "naam@voorbeeld.nl"


def test_startpagina():
    assert kies_startpagina({"Overzicht": ["paginas/startscherm.py"]}) == "paginas/startscherm.py"
    assert kies_startpagina({"Logistiek": ["paginas/voorraad.py"]}) == "paginas/voorraad.py"
