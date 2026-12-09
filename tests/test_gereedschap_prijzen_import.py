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
    # Nieuw gereedschap zonder leesbare prijs komt wel in de lijst (zonder prijs)
    assert uit["E"]["status"] == "Nieuw" and uit["E"]["nieuw"] is None
    assert len(uit) == 5                           # dubbele code telt maar één keer


def test_goedkoper():
    tabel = pd.DataFrame({"code": ["B"], "prijs": ["15"]})
    uit = vergelijk(tabel, "code", None, "prijs", ARTIKELEN, PRIJZEN)
    assert uit[0]["status"] == "Goedkoper" and uit[0]["verschil"] == -5.0


def test_gereedschapslijst_zonder_prijzen():
    from utils.gereedschap_prijzen_import import GEEN
    tabel = pd.DataFrame({"code": ["a", "X1"], "naam": ["Frees", "Nieuwe boor"]})
    uit = {r["code"]: r for r in vergelijk(tabel, "code", "naam", GEEN, ARTIKELEN, PRIJZEN)}
    assert uit["A"]["status"] == "Al in de lijst"
    assert uit["X1"]["status"] == "Nieuw" and uit["X1"]["nieuw"] is None
    assert uit["X1"]["omschrijving"] == "Nieuwe boor"


def test_overnemen_zonder_prijzen_slaat_alleen_gereedschap_op(monkeypatch):
    from tests.nep_supabase import NepSupabase
    from utils import gereedschap_kosten_opslag as op
    db = NepSupabase({"gereedschap_artikelen": [], "gereedschap_prijzen": []})
    monkeypatch.setattr(op, "_sb", lambda: db)
    monkeypatch.setattr(op, "huidige_email", lambda: "beheerder@example.invalid")
    op.neem_import_over([{"code": f"G{i}", "omschrijving": "Frees", "nieuw": None,
                          "status": "Nieuw"} for i in range(1200)])
    assert len(db.tabellen["gereedschap_artikelen"]) == 1200
    assert db.tabellen["gereedschap_prijzen"] == []


def test_export_kast_met_status_nieuw_en_nageslepen():
    # Verzonnen voorbeeld in de vorm van de export van de gereedschapskast
    tabel = pd.DataFrame({
        "Opslagplaats": ["1", "2", "3", "4", "5", "6"],
        "Artikel": ["10001", "10001", "10002", "10002", "10003", None],
        "Omschrijving": ["Frees\n8mm", "Frees", "Boor", "Boor", "Tap", None],
        "Artikel status": ["Nieuw", "Nageslepen", "Nieuw", "Nieuw", "Gebruikt", None],
        "Prijs1 [€]": ["50", "30", "0", "12.5", "0", None],
        "Barcode": ["111", "111", "222", "222", "333", None],
    })
    code, naam, prijs = raad_kolommen(tabel)
    assert (code, naam, prijs) == ("Artikel", "Omschrijving", "Prijs1 [€]")  # niet Barcode
    from utils.gereedschap_prijzen_import import raad_status_kolom
    status = raad_status_kolom(tabel)
    assert status == "Artikel status"
    artikelen = [{"code": "10001"}, {"code": "10002"}]
    prijzen = {"10001": 50.0}
    uit = {r["code"]: r for r in vergelijk(tabel, code, naam, prijs, artikelen, prijzen, status)}
    assert len(uit) == 3                                   # lege regels tellen niet
    assert uit["10001"]["omschrijving"] == "Frees 8mm"
    assert uit["10001"]["status"] == "Nageslepen prijs"    # nieuwprijs gelijk, naslijpprijs nieuw
    assert uit["10001"]["nieuw_nageslepen"] == 30.0
    assert uit["10002"]["status"] == "Nieuwe prijs" and uit["10002"]["nieuw"] == 12.5  # 0 telt niet
    assert uit["10003"]["status"] == "Nieuw" and uit["10003"]["nieuw"] is None  # Gebruikt: geen prijs


def test_overnemen_vraagt_de_gebruiker_maar_een_keer(monkeypatch):
    # Elke vraag naar de ingelogde gebruiker gaat over internet: maar één keer per import
    from tests.nep_supabase import NepSupabase
    from utils import gereedschap_kosten_opslag as op
    db = NepSupabase({"gereedschap_artikelen": [], "gereedschap_prijzen": [], "gereedschap_barcodes": []})
    monkeypatch.setattr(op, "_sb", lambda: db)
    teller = []
    monkeypatch.setattr(op, "huidige_email", lambda: teller.append(1) or "beheerder@example.invalid")
    op.neem_import_over([{"code": f"G{i}", "omschrijving": "", "nieuw": 1.0, "status": "Nieuw",
                          "barcode": str(i), "barcode_nieuw": True} for i in range(50)])
    assert len(teller) == 1
    assert len(db.tabellen["gereedschap_artikelen"]) == 50
