# Prijslijst van de leverancier inlezen en vergelijken (verzonnen voorbeeldprijzen).
import pandas as pd

from utils.gereedschap_prijzen_import import lees_bestand, parse_prijs, raad_kolommen, vergelijk

ARTIKELEN = [{"code": "A"}, {"code": "B"}, {"code": "C"}]
PRIJZEN = {"A": 10.0, "B": 20.0}


def test_parse_prijs_nederlands_en_engels():
    assert parse_prijs("€ 1.234,56") == 1234.56
    assert parse_prijs("12,5") == 12.5
    assert parse_prijs("12.50") == 12.5
    assert parse_prijs("1,234.50") == 1234.5
    assert parse_prijs(7) == 7.0
    assert parse_prijs("n.v.t.") is None
    assert parse_prijs(None) is None


def test_csv_met_puntkomma_en_kolommen_raden():
    inhoud = "Bestelcode;Benaming;Prijs (€)\nA;Frees;10,00\nB;Boor;22,50\n".encode()
    tabel = lees_bestand(inhoud, "lijst.csv")
    assert raad_kolommen(tabel) == ("Bestelcode", "Benaming", "Prijs (€)")


def test_vergelijk_alle_statussen():
    tabel = pd.DataFrame({
        "code": ["a", "B", "C", "D", "E", "A"],  # a = A in kleine letters; laatste A is dubbel
        "naam": ["Frees", "Boor", "Tap", "Nieuw", "Kapot", "Dubbel"],
        "prijs": ["10,00", "22,50", "5", "7,25", "geen", "99"],
    })
    uit = {r["code"]: r for r in vergelijk(tabel, "code", "naam", "prijs", ARTIKELEN, PRIJZEN)}
    assert uit["A"]["status"] == "Gelijk"          # hoofdletters maken niet uit
    assert uit["B"]["status"] == "Duurder" and uit["B"]["verschil"] == 2.5
    assert uit["C"]["status"] == "Nieuwe prijs"    # bekend gereedschap, nog geen prijs
    assert uit["D"]["status"] == "Nieuw"
    assert uit["E"]["status"] == "Geen prijs"
    assert len(uit) == 5                           # dubbele code telt maar één keer


def test_goedkoper():
    tabel = pd.DataFrame({"code": ["B"], "prijs": ["15"]})
    uit = vergelijk(tabel, "code", None, "prijs", ARTIKELEN, PRIJZEN)
    assert uit[0]["status"] == "Goedkoper" and uit[0]["verschil"] == -5.0
