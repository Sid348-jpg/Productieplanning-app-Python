# Het menu (utils/menu.py): hoofdkopjes, namen en de kop bovenaan elke pagina.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from utils.menu import PAGINAS, menu_indeling, titel_van

MAP = Path(__file__).resolve().parent.parent


def test_collega_ziet_geen_finance_en_beheer():
    indeling = menu_indeling(is_beheerder=False, heeft_finance_toegang=False)
    assert list(indeling) == ["Overzicht", "Verspaning", "Assemblage", "Kwaliteit", "Onderhoud", "Logistiek"]


def test_finance_zonder_beheer():
    indeling = menu_indeling(is_beheerder=False, heeft_finance_toegang=True)
    assert "Finance" in indeling
    assert "Beheer" not in indeling


def test_beheerder_ziet_alles_met_beheer_onderaan():
    indeling = menu_indeling(is_beheerder=True, heeft_finance_toegang=True, heeft_kosten_toegang=True)
    assert list(indeling)[-2:] == ["Finance", "Beheer"]
    alle = [b for bestanden in indeling.values() for b in bestanden]
    assert sorted(alle) == sorted(PAGINAS)  # elke pagina precies één keer


def test_nieuwe_namen():
    assert titel_van("paginas/afkeur.py") == "Non-conformiteiten"
    assert titel_van("paginas/gereedschap.py") == "Gereedschap test"
    assert titel_van("paginas/planning.py") == "Productieplanning"
    assert "paginas/planning.py" in menu_indeling(False, False)["Verspaning"]


def test_elke_pagina_bestaat_en_gebruikt_de_kop():
    for bestand in PAGINAS:
        tekst = (MAP / bestand).read_text(encoding="utf-8")
        assert f'pagina_kop("{bestand}")' in tekst, bestand
        assert "st.title(" not in tekst, bestand


def test_kop_toont_kopje_titel_en_uitleg():
    def pagina():
        from utils.menu import pagina_kop
        pagina_kop("paginas/afkeur.py")

    at = AppTest.from_function(pagina).run()
    assert not at.exception
    assert at.title[0].value == "Non-conformiteiten"
    assert "afgekeurde onderdelen" in at.caption[0].value
    kop = at.get("html")[0].proto.body
    assert "Kwaliteit" in kop and "Non-conformiteiten" in kop


def test_gereedschapskosten_alleen_met_toegang():
    zonder = menu_indeling(False, False)["Verspaning"]
    met = menu_indeling(False, False, heeft_kosten_toegang=True)["Verspaning"]
    assert "paginas/gereedschap_boeken.py" not in zonder  # boeken bestaat niet meer
    assert "paginas/gereedschap_kosten.py" not in zonder
    assert "paginas/gereedschap_kosten.py" in met


def test_tijdsanalyse_onder_verspaning_alleen_voor_beheerder():
    from utils.menu import toewijsbare_paginas
    assert "paginas/tijden.py" in menu_indeling(True, False)["Verspaning"]
    assert "paginas/tijden.py" not in menu_indeling(False, True, True)["Verspaning"]
    assert "paginas/tijden.py" not in toewijsbare_paginas()
    # ook niet als hij (per ongeluk) aan een collega is toegewezen
    assert "paginas/tijden.py" not in menu_indeling(False, False, toegewezen=["paginas/tijden.py"]).get(
        "Verspaning", [])


def _gebruikers_pagina(is_beheerder):
    from unittest.mock import patch
    with patch("utils.gebruikers.laad_alle", return_value=([], None)), \
            patch("utils.gebruikers.laad_assemblage_rechten", return_value={}), \
            patch("utils.gebruikers.laad_volg_rechten", return_value={}):
        at = AppTest.from_file(str(MAP / "paginas" / "gebruikers.py"), default_timeout=30)
        at.secrets["SUPABASE_SERVICE_KEY"] = "voorbeeld"
        at.session_state["is_beheerder"] = is_beheerder
        return at.run()


def test_gebruikers_eigen_pagina_alleen_voor_beheerder():
    from utils.menu import toewijsbare_paginas
    assert menu_indeling(True, False)["Beheer"] == ["paginas/beheer.py", "paginas/gebruikers.py"]
    assert "paginas/gebruikers.py" not in toewijsbare_paginas()

    at = _gebruikers_pagina(True)
    assert not at.exception
    assert at.title[0].value == "Gebruikers"
    assert "Nieuwe gebruiker" in [s.value for s in at.subheader]

    at = _gebruikers_pagina(False)
    assert "alleen voor de beheerder" in at.error[0].value
    assert not at.title and not at.subheader
