# Stellingformulier (utils/stelling_formulier.py en paginas/stelling.py).
from pathlib import Path

from streamlit.testing.v1 import AppTest

from utils import stelling_formulier as sf

MAP = Path(__file__).resolve().parent.parent


def test_niveaus_van_boven_naar_onder():
    assert sf.niveau_letters(5) == ["E", "D", "C", "B", "A"]
    assert sf.niveau_letters(1) == ["A"]


def test_plekcode():
    assert sf.plekcode("a01", 1, "B", 2) == "A01 01 B02"
    assert sf.plekcode("", None, "A", 3) == "____ __ A03"


def test_secties():
    assert sf.secties_lijst(None, None) == [None]
    assert sf.secties_lijst(3, None) == [3]
    assert sf.secties_lijst(3, 1) == [3]  # tot kleiner dan van: alleen van
    assert sf.secties_lijst(1, 4) == [1, 2, 3, 4]
    assert len(sf.secties_lijst(1, 500)) == sf.MAX_SECTIES


def test_pdf_een_vel_per_sectie():
    pdf = sf.pdf_stelling("A01", 1, 3)
    assert pdf.startswith(b"%PDF")
    assert b"/Count 3" in pdf


def test_pdf_leeg_en_grenzen():
    assert b"/Count 1" in sf.pdf_stelling()
    assert sf.pdf_stelling("X", 1, 1, niveaus=99, plekken=0, regels=99).startswith(b"%PDF")


def test_pagina_maakt_formulier():
    at = AppTest.from_file(str(MAP / "paginas" / "stelling.py")).run()
    assert not at.exception
    at.text_input[0].input("A01")
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state.stelling_pdf.startswith(b"%PDF")
