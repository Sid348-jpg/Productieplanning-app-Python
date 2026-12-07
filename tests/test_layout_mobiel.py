# Controleert de opmaakregels in app.py die het verspringen op telefoon en tablet voorkomen.
from pathlib import Path

APP = (Path(__file__).parent.parent / "app.py").read_text(encoding="utf-8")


def test_cookie_onderdeel_haalt_bij_openen_geen_cookies_op():
    # Staat "cookies" al in session_state, dan start het onderdeel de pagina niet nog een keer
    vooraf = APP.index('st.session_state["cookies"] = dict(st.context.cookies)')
    assert vooraf < APP.index('CookieController(key="cookies")')


def test_cookie_onderdeel_staat_altijd_in_verborgen_vak():
    for opdracht in ("cookies.set(", "cookies.remove("):
        plek = APP.index(opdracht)
        regel_ervoor = APP[:plek].rstrip().splitlines()[-1]
        assert 'with st.container(key="cookie_vak"):' in regel_ervoor
    assert ".st-key-cookie_vak" in APP


def test_invoervelden_16_pixels_op_aanraakscherm():
    # Een iPhone zoomt in bij een letter kleiner dan 16 pixels
    assert "@media (max-width: 700px), (pointer: coarse)" in APP
    assert "font-size: 16px !important;" in APP


def test_iphone_zoomt_niet_vanzelf_in():
    assert "maximum-scale=1" in APP
    assert "iPhone|iPad|iPod" in APP
