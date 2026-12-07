"""Tests voor het lokale programma Gereedschapsverbruik (lokaal/gereedschapsverbruik).

Alle bedragen, nummers en omschrijvingen zijn verzonnen voorbeeldgegevens.
"""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lokaal" / "gereedschapsverbruik"))

import verbruik as vb  # noqa: E402

KOP = ["Location", "Artikel", "Omschrijving", "Artikel leverancier", "Prijs1 [€]",
       "Artikel status", "Total Quantity", "Totale kosten [€]"]


def maak_export(pad, regels, totaal="som", kop_vooraf=0):
    """Schrijft een voorbeeldexport in dezelfde vorm als die van de TM-kast:
    kopregel, dan een regel met alleen het totaal, dan de gereedschappen."""
    rijen = [[None] * len(KOP) for _ in range(kop_vooraf)] + [KOP]
    if totaal == "som":
        totaal = sum(r[4] * r[6] for r in regels)
    if totaal is not None:
        rijen.append([None] * 7 + [totaal])
    for r in regels:
        rijen.append(list(r) + [r[4] * r[6]])
    pd.DataFrame(rijen).to_excel(pad, header=False, index=False)
    return pad


VOORBEELD = [
    ["TM", 90001, "VOORBEELD wisselplaat A", 111000111, 10.0, "Nieuw", 10],
    ["TM", 90002, "VOORBEELD frees\nB", 9000222000, 50.0, "Nieuw", 2],
    ["TM", 90003, "VOORBEELD boor C", 9000333000, 100.0, "Nieuw", -1],
]


@pytest.fixture
def conn(tmp_path):
    c = vb.verbinding(tmp_path / "test.db")
    yield c
    c.close()


# ---------------------------------------------------------------- inlezen

def test_lees_export_regels_en_totaal(tmp_path):
    regels, totaal = vb.lees_export(maak_export(tmp_path / "e.xlsx", VOORBEELD))
    assert len(regels) == 3
    assert totaal == pytest.approx(100 + 100 - 100)
    eerste = regels.iloc[0]
    assert eerste["artikel"] == "90001"            # geen '90001.0'
    assert eerste["artikel_leverancier"] == "111000111"
    assert regels.iloc[1]["omschrijving"] == "VOORBEELD frees B"  # regeleinde weg
    assert regels.iloc[2]["aantal"] == -1          # retour blijft negatief
    assert regels.iloc[2]["kosten"] == pytest.approx(-100)
    assert vb.controle_totaal(regels, totaal) is None


def test_lees_export_kopregel_niet_bovenaan(tmp_path):
    regels, _ = vb.lees_export(maak_export(tmp_path / "e.xlsx", VOORBEELD, kop_vooraf=2))
    assert len(regels) == 3


def test_controle_totaal_wijkt_af(tmp_path):
    regels, totaal = vb.lees_export(maak_export(tmp_path / "e.xlsx", VOORBEELD, totaal=999.0))
    assert vb.controle_totaal(regels, totaal) == (pytest.approx(100.0), 999.0)


def test_zonder_totaalregel(tmp_path):
    regels, totaal = vb.lees_export(maak_export(tmp_path / "e.xlsx", VOORBEELD, totaal=None))
    assert totaal is None and len(regels) == 3
    assert vb.controle_totaal(regels, totaal) is None


def test_verkeerd_bestand(tmp_path):
    pad = tmp_path / "x.xlsx"
    pd.DataFrame([["iets", "anders"], [1, 2]]).to_excel(pad, header=False, index=False)
    with pytest.raises(vb.ExportFout):
        vb.lees_export(pad)


def test_kosten_uitrekenen_als_kolom_ontbreekt(tmp_path):
    pad = tmp_path / "e.xlsx"
    pd.DataFrame([KOP[:7], ["TM", 1, "A", 2, 3.5, "Nieuw", 4]]).to_excel(
        pad, header=False, index=False)
    regels, totaal = vb.lees_export(pad)
    assert regels.iloc[0]["kosten"] == pytest.approx(14.0)
    assert totaal is None


# ---------------------------------------------------------------- week

def test_week_uit_bestandsnaam():
    # Export van maandag 30-11-2026 hoort bij week 48
    assert vb.datum_uit_bestandsnaam("fd85-30-11-2026.xlsx") == date(2026, 11, 30)
    assert vb.week_voor_export("30-11-2026.xlsx") == (2026, 48)
    # Vrijdag van week 48: ook week 48
    assert vb.week_voor_export("27-11-2026.xlsx") == (2026, 48)
    # Jaarwisseling: maandag 4-1-2027 -> week 53 van 2026
    assert vb.week_voor_export("04-01-2027.xlsx") == (2026, 53)


def test_week_zonder_datum_in_naam():
    assert vb.datum_uit_bestandsnaam("export.xlsx") is None
    assert vb.week_voor_export("export.xlsx", vandaag=date(2026, 11, 30)) == (2026, 48)


# ---------------------------------------------------------------- opslaan

def regels_van(lijst):
    return pd.DataFrame([{"locatie": "TM", "artikel": str(a), "omschrijving": o,
                          "artikel_leverancier": "", "prijs": p, "status": "Nieuw",
                          "aantal": n, "kosten": p * n} for a, o, p, n in lijst])


def test_week_opslaan_en_vervangen(conn):
    vb.sla_week_op(conn, 2026, 47, regels_van([(1, "A", 10.0, 1)]), "a.xlsx")
    vb.sla_week_op(conn, 2026, 48, regels_van([(1, "A", 10.0, 2), (2, "B", 5.0, 1)]))
    assert vb.week_bestaat(conn, 2026, 48)
    # Week 48 opnieuw inlezen: vervangt alleen week 48, telt niet dubbel
    vb.sla_week_op(conn, 2026, 48, regels_van([(1, "A", 10.0, 3)]))
    w = vb.weken(conn)
    assert list(w["week"]) == [47, 48]
    assert list(w["regels"]) == [1, 1]
    assert list(w["kosten"]) == [10.0, 30.0]


def test_week_verwijderen(conn):
    vb.sla_week_op(conn, 2026, 47, regels_van([(1, "A", 10.0, 1)]))
    vb.sla_week_op(conn, 2026, 48, regels_van([(1, "A", 10.0, 2)]))
    vb.verwijder_week(conn, 2026, 47)
    assert list(vb.weken(conn)["week"]) == [48]
    assert len(vb.verbruik(conn)) == 1


def test_verbruik_periode_over_jaargrens(conn):
    vb.sla_week_op(conn, 2026, 52, regels_van([(1, "A", 1.0, 1)]))
    vb.sla_week_op(conn, 2027, 1, regels_van([(1, "A", 1.0, 2)]))
    vb.sla_week_op(conn, 2027, 2, regels_van([(1, "A", 1.0, 3)]))
    assert list(vb.verbruik(conn, (2026, 52), (2027, 1))["aantal"]) == [1, 2]


# ---------------------------------------------------------------- optellen

def test_kerncijfers_en_per_gereedschap(conn):
    vb.sla_week_op(conn, 2026, 47, regels_van([(1, "A", 10.0, 4), (2, "B", 50.0, 1)]))
    vb.sla_week_op(conn, 2026, 48, regels_van([(1, "A", 12.0, 2), (2, "B", 50.0, -1),
                                               (3, "C", 5.0, 1)]))
    regels = vb.verbruik(conn)
    k = vb.kerncijfers(regels)
    assert k["kosten"] == pytest.approx(40 + 50 + 24 - 50 + 5)
    assert k["uitgenomen"] == 8 and k["retour"] == 1
    assert k["gereedschappen"] == 3 and k["weken"] == 2
    assert k["kosten_per_week"] == pytest.approx(69 / 2)

    pg = vb.per_gereedschap(regels)
    assert list(pg["artikel"]) == ["1", "3", "2"]       # duurste eerst
    a = pg.iloc[0]
    assert a["kosten"] == pytest.approx(64) and a["netto"] == 6
    assert a["laatste_prijs"] == 12.0 and a["weken"] == 2
    b = pg[pg["artikel"] == "2"].iloc[0]
    assert b["uitgenomen"] == 1 and b["retour"] == 1 and b["netto"] == 0
    assert pg["aandeel"].sum() == pytest.approx(100)

    pw = vb.per_week(regels)
    assert list(pw["week_label"]) == ["2026-47", "2026-48"]
    assert list(pw["kosten"]) == [pytest.approx(90), pytest.approx(-21)]

    hist = vb.geschiedenis(regels, "1")
    assert list(hist["aantal"]) == [4, 2] and list(hist["prijs"]) == [10.0, 12.0]

    pr = vb.prijswijzigingen(regels)
    assert list(pr["artikel"]) == ["1"]
    assert pr.iloc[0]["verschil_pct"] == pytest.approx(20)


def test_lege_gegevens():
    leeg = pd.DataFrame(columns=["jaar", "week", "artikel", "omschrijving",
                                 "artikel_leverancier", "prijs", "status", "aantal", "kosten"])
    assert vb.kerncijfers(leeg)["kosten"] == 0
    assert vb.per_gereedschap(leeg).empty and vb.per_week(leeg).empty
    assert vb.prijswijzigingen(leeg).empty


def test_euro_en_excel():
    assert vb.euro(1234.5) == "€ 1.234,50"
    assert vb.euro(-60, 0) == "€ -60"
    data = vb.excel([("Blad", pd.DataFrame({"a": [1]}))])
    assert data[:2] == b"PK"


# ---------------------------------------------------------------- toegang (telefoon)

import toegang as tg  # noqa: E402


def test_lokaal_of_netwerk():
    assert tg.is_lokaal(None) and tg.is_lokaal("")          # localhost: geen IP
    assert tg.is_lokaal("127.0.0.1") and tg.is_lokaal("::1")
    assert not tg.is_lokaal("192.168.1.20")
    assert not tg.is_lokaal("onzin")


def test_wachtwoord(tmp_path):
    pad = tg.instellingen_pad(tmp_path / "gegevens" / "verbruik.db")
    assert not tg.wachtwoord_ingesteld(pad)
    assert not tg.controleer(pad, "iets")                  # zonder wachtwoord: dicht
    assert tg.stel_wachtwoord_in(pad, "kort") is not None  # te kort
    assert tg.stel_wachtwoord_in(pad, "voorbeeld123") is None
    assert tg.wachtwoord_ingesteld(pad)
    assert tg.controleer(pad, "voorbeeld123")
    assert not tg.controleer(pad, "voorbeeld124") and not tg.controleer(pad, None)
    assert "voorbeeld123" not in pad.read_text()           # alleen een hash
    tg.wis_wachtwoord(pad)
    assert not tg.wachtwoord_ingesteld(pad) and not tg.controleer(pad, "voorbeeld123")


def test_qr_code():
    png = tg.qr_png("http://192.168.1.20:8510")
    assert png is None or png[:4] == b"\x89PNG"


# ---------------------------------------------------------------- scherm (AppTest)

APP = str(Path(__file__).resolve().parent.parent / "lokaal" / "gereedschapsverbruik" / "app.py")


def start_app(tmp_path, monkeypatch, lokaal):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("GEREEDSCHAPSVERBRUIK_DB", str(tmp_path / "verbruik.db"))
    monkeypatch.setattr(tg, "is_lokaal", lambda ip: lokaal)
    return AppTest.from_file(APP, default_timeout=30)


def test_scherm_op_laptop_zonder_wachtwoord(tmp_path, monkeypatch):
    at = start_app(tmp_path, monkeypatch, lokaal=True).run()
    assert not at.exception
    assert [t.label for t in at.tabs][-1] == "Telefoon"


def test_scherm_telefoon_dicht_zonder_wachtwoord(tmp_path, monkeypatch):
    at = start_app(tmp_path, monkeypatch, lokaal=False).run()
    assert not at.exception
    assert "nog niet ingesteld" in at.warning[0].value
    assert not at.tabs


def test_scherm_telefoon_inloggen(tmp_path, monkeypatch):
    tg.stel_wachtwoord_in(tg.instellingen_pad(tmp_path / "verbruik.db"), "voorbeeld123")
    at = start_app(tmp_path, monkeypatch, lokaal=False).run()
    at.text_input[0].input("fout12345")
    at.button[0].click().run()
    assert "klopt niet" in at.error[0].value and not at.tabs
    at.text_input[0].input("voorbeeld123")
    at.button[0].click().run()
    assert not at.exception
    labels = [t.label for t in at.tabs]
    assert labels == ["Overzicht", "Per gereedschap", "Inlezen", "Weken"]  # geen Telefoon


# ---------------------------------------------------------------- Tailscale (van buiten het bedrijf)

def test_tailscale_status_lezen():
    import json
    status = {"BackendState": "Running",
              "Self": {"DNSName": "laptop.voorbeeld-net.ts.net.",
                       "TailscaleIPs": ["100.64.0.7", "fd7a:115c:a1e0::7"]}}
    assert tg.lees_tailscale_status(json.dumps(status)) == {
        "naam": "laptop.voorbeeld-net.ts.net", "ip": "100.64.0.7"}
    status["Self"]["DNSName"] = ""                       # MagicDNS uit: alleen IP
    assert tg.lees_tailscale_status(json.dumps(status)) == {"naam": None, "ip": "100.64.0.7"}
    status["BackendState"] = "NeedsLogin"                # niet ingelogd
    assert tg.lees_tailscale_status(json.dumps(status)) is None
    assert tg.lees_tailscale_status("") is None
    assert tg.lees_tailscale_status(json.dumps({"Self": {}})) is None


def test_tailscale_niet_geinstalleerd(monkeypatch):
    import shutil
    monkeypatch.setattr(shutil, "which", lambda naam: None)
    monkeypatch.setattr(tg, "TAILSCALE_WINDOWS", "/bestaat/niet")
    monkeypatch.setattr(tg, "TAILSCALE_MAC", "/bestaat/ook/niet")
    assert tg.tailscale_adres() is None


def test_scherm_telefoon_tab_toont_tailscale(tmp_path, monkeypatch):
    monkeypatch.setattr(tg, "tailscale_adres",
                        lambda: {"naam": "laptop.voorbeeld-net.ts.net", "ip": "100.64.0.7"})
    at = start_app(tmp_path, monkeypatch, lokaal=True).run()
    assert not at.exception
    teksten = " ".join(m.value for m in at.markdown)
    assert "http://laptop.voorbeeld-net.ts.net:" in teksten


# ---------------------------------------------------------------- meerdere exports tegelijk

def export(jaar, week, lijst, naam=""):
    return {"jaar": jaar, "week": week, "regels": regels_van(lijst),
            "bestandsnaam": naam or f"VOORBEELD-{week}.xlsx", "totaal_export": None}


def test_dubbele_weken():
    lijst = [export(2026, 47, [(1, "A", 1.0, 1)]), export(2026, 48, [(1, "A", 1.0, 1)]),
             export(2026, 47, [(1, "A", 1.0, 1)])]
    assert vb.dubbele_weken(lijst) == ["2026-47"]
    assert vb.dubbele_weken(lijst[:2]) == []


def test_meerdere_exports_erbij_opslaan(conn):
    vb.sla_week_op(conn, 2026, 46, regels_van([(1, "A", 10.0, 1)]))
    uitslag = vb.sla_exports_op(conn, [export(2026, 48, [(1, "A", 10.0, 2)]),
                                       export(2026, 47, [(1, "A", 10.0, 3)])])
    assert uitslag == {"nieuw": ["2026-47", "2026-48"], "vervangen": [], "overgeslagen": []}
    assert list(vb.weken(conn)["week"]) == [46, 47, 48]     # oude week blijft


def test_meerdere_exports_bestaande_week(conn):
    vb.sla_week_op(conn, 2026, 47, regels_van([(1, "A", 10.0, 1)]))
    lijst = [export(2026, 47, [(1, "A", 10.0, 5)]), export(2026, 48, [(1, "A", 10.0, 2)])]
    # Zonder vervangen: bestaande week blijft zoals hij was
    uitslag = vb.sla_exports_op(conn, lijst)
    assert uitslag["overgeslagen"] == ["2026-47"] and uitslag["nieuw"] == ["2026-48"]
    assert list(vb.weken(conn)["kosten"]) == [10.0, 20.0]
    # Met vervangen: week 47 vervangen, niets dubbel
    uitslag = vb.sla_exports_op(conn, lijst, vervangen=True)
    assert uitslag["vervangen"] == ["2026-47", "2026-48"]
    assert list(vb.weken(conn)["kosten"]) == [50.0, 20.0]


def test_meerdere_exports_zelfde_week_geweigerd(conn):
    with pytest.raises(ValueError):
        vb.sla_exports_op(conn, [export(2026, 48, [(1, "A", 1.0, 1)]),
                                 export(2026, 48, [(2, "B", 1.0, 1)])])
    assert vb.weken(conn).empty                             # niets opgeslagen
