# Gereedschapsbeheer: plek, zoeken en de pagina. Nep-database, nooit de echte Supabase.
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import houders as hd
from utils.opslag import nieuwe_versie

H1 = {"id": "a", "nummer": "H-2", "soort": "VHM frees", "diameter": 12, "uitsteeklengte": 50,
      "machine": "H50-1", "magazijnnummer": 7, "kardex_la": None, "kardex_plek": None}
H2 = {"id": "b", "nummer": "H-10", "soort": "VHM frees", "diameter": 12, "uitsteeklengte": 30,
      "machine": None, "magazijnnummer": None, "kardex_la": 3, "kardex_plek": 14}


def test_plek():
    assert hd.plek_tekst(H1) == "H50-1, magazijn 7"
    assert hd.plek_tekst(H2) == "Kardex la 3, plek 14"
    assert hd.plek_velden("Kardex", la=3) is None
    assert hd.plek_velden("H50-1") is None
    bezet = hd.plek_velden("Kardex", la=3, plek=14)
    assert hd.bezet_door([H1, H2], bezet) == H2
    assert hd.bezet_door([H1, H2], bezet, eigen_id="b") is None
    assert hd.nummer_bestaat([H1], "h-2") and not hd.nummer_bestaat([H1], "h-2", "a")


def test_zoeken():
    assert [h["id"] for h in hd.zoek([H2, H1])] == ["a", "b"]  # H-2 voor H-10
    assert hd.zoek([H1, H2], diameter=12, min_uitsteek=45) == [H1]
    assert hd.zoek([H1, H2], waar="Kardex") == [H2]
    assert hd.zoek([H1, H2], tekst="h-10") == [H2]


def _pagina(db, mag):
    nieuwe_versie()
    at = AppTest.from_file("../paginas/gereedschap_beheer.py", default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["mag_gereedschap"] = mag
    at.run()
    assert not at.exception
    return at


def _db():
    return NepSupabase({"gereedschap_houders": [dict(H1), dict(H2)]})


def test_zonder_recht_wel_verplaatsen_niet_toevoegen():
    db = _db()
    at = _pagina(db, False)
    assert not at.tabs
    at.selectbox(key="z_houder").set_value("a").run()
    assert not [b for b in at.button if b.key.startswith(("wijz", "weg", "nieuw"))]
    sleutel = "verpl_a_H50-1, magazijn 7"
    at.selectbox(key=f"{sleutel}_waar").set_value("Kardex").run()
    at.number_input(key=f"{sleutel}_la").set_value(3)
    at.number_input(key=f"{sleutel}_plek").set_value(14)
    at.button(key="verpl_knop_a").click().run()
    assert "al bezet door houder H-10" in at.warning[0].value
    at.number_input(key=f"{sleutel}_plek").set_value(15)
    at.button(key="verpl_knop_a").click().run()
    assert not at.exception
    assert db.tabellen["gereedschap_houders"][0]["kardex_plek"] == 15


def test_nieuwe_houder():
    db = _db()
    at = _pagina(db, True)
    at.text_input(key="nieuw_0_nummer").set_value("H-11")
    at.selectbox(key="nieuw_0_waar").set_value("H50-2").run()
    at.number_input(key="nieuw_0_mag").set_value(1)
    at.button(key="nieuw_opslaan").click().run()
    assert not at.exception
    nieuw = db.tabellen["gereedschap_houders"][-1]
    assert (nieuw["nummer"], nieuw["machine"], nieuw["magazijnnummer"]) == ("H-11", "H50-2", 1)
