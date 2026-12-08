# Kolombreedte passend bij de langste tekst (voorbeeldteksten).
from utils.tabel_stijl import kolom_breedte


def test_breedte_volgt_langste_tekst():
    kort = kolom_breedte(["AB"], "Code")
    lang = kolom_breedte(["AB", "Een veel langere omschrijving"], "Code")
    assert lang > kort
    assert lang == len("Een veel langere omschrijving") * 8 + 34


def test_kopje_telt_mee_en_lege_waarden_niet():
    assert kolom_breedte(["", None, "nan"], "Start volgend") == len("Start volgend") * 8 + 34


def test_pil_zonder_statusteken_met_extra_ruimte():
    assert kolom_breedte(["🟢 In productie"], "Status", pil=True) == len("In productie") * 8 + 34 + 22
