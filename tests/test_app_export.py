# APP_EXPORT.xlsx: het ene Bemet-rapport (utils/app_export.py en het deel in auto_import.py).
# Alle gegevens zijn verzonnen; nooit de echte database, nooit ntfy.
import datetime as dt
import io
import os
import zipfile
from types import SimpleNamespace
from xml.sax.saxutils import escape

import pytest

import auto_import
from tests.nep_supabase import NepSupabase
from utils import app_export as ae
from utils import assemblage

VANDAAG = dt.date.today()


# ---------------- Een nagemaakt xlsx-bestand ----------------
def regel(soort, *velden):
    """Een regel zoals het rapport hem maakt: soort + 7 kolommen met elk 3 velden."""
    velden = [str(v) for v in velden] + [""] * (ae.AANTAL_VELDEN - len(velden))
    return [soort] + ["|".join(velden[i:i + 3]) for i in range(0, ae.AANTAL_VELDEN, 3)]


def xlsx(regels, inline=False):
    """Lege cellen ontbreken, zoals in het bestand van Bemet; standaard met gedeelde teksten."""
    teksten, rijen = [], []
    for nummer, waarden in enumerate(regels, start=1):
        cellen = ""
        for letter, waarde in zip("ABCDEFGH", waarden):
            if waarde == "":
                continue
            if inline:
                cellen += f'<c r="{letter}{nummer}" t="inlineStr"><is><t>{escape(waarde)}</t></is></c>'
            else:
                teksten.append(waarde)
                cellen += f'<c r="{letter}{nummer}" t="s"><v>{len(teksten) - 1}</v></c>'
        rijen.append(f'<row r="{nummer}">{cellen}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    uit = io.BytesIO()
    with zipfile.ZipFile(uit, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{''.join(rijen)}</sheetData></worksheet>")
        if not inline:
            si = "".join(f"<si><t>{escape(t)}</t></si>" for t in teksten)
            z.writestr("xl/sharedStrings.xml", f"<sst {ns}>{si}</sst>")
    return uit.getvalue()


def order(nr, status, artikel, omschrijving="Voorbeeld", klant="Klant Test", serie="10", gemaakt="0",
          invoer="2026-11-02 08:00:00+01", pm=("false",) * 5, tws=""):
    return regel("ORDER", nr, status, "P1", klant, artikel, omschrijving, "2026-11-03 09:00:00.5+01",
                 "2027-01-15", "2027-01-20", serie, serie, gemaakt, invoer, tws, *pm)


def bewerking(nr="90000001", uren="6.6666666666666667", gewijzigd=None):
    gewijzigd = gewijzigd or f"{VANDAAG.isoformat()} 06:00:00.123456+01"
    return regel("BEWERKING", "8", "", "Klant Test", nr, "F.TEST.01", "Deksel", "2026-10-09", "2026-10-16",
                 "2026-10-14", uren, "400", "AFPERS", "1.5", "3", "0", "2026-41", "0", "I", gewijzigd)


def uren(datum="2026-12-21", week="2026-52"):
    return regel("UREN", "001", "Operator Test", "DR001", week, datum, "3.930000001", "1234567")


def artikel(nr, omschrijving, voorraad="5.0", prijs="1.2345"):
    return regel("ARTIKEL", nr, omschrijving, voorraad, "0", "300", prijs, "2.5", "10")


def inkoop(nr="90000001", soort="3010", besteld="J", ontvangen="N", ink="2600001",
           omschrijving="Staf voorbeeld", ingevoerd="2026-11-01 10:00:00+01"):
    return regel("INKOOP", besteld, ontvangen, soort, nr, ink, omschrijving, "100", ingevoerd,
                 "2027-01-10", "0", "", "Leverancier Test")


def voorbeeld():
    return [
        order("90000001", "8", "F.TEST.01", pm=("false", "false", "false", "false", "true")),
        order("90000002", "8", "S.TEST.02", invoer=""),
        order("90000003", "7", "F.TEST.03"),
        order("90000004", "8", "P.GW80.TEST", serie="10", gemaakt="4", tws="TWS.10,08",
              pm=("false", "false", "false", "false", "true")),
        order("90000005/001", "E", "SP.GW.TEST", serie="2", gemaakt="2"),
        order("90000006", "E", "P.GW80.OUD", serie="3", gemaakt="3"),
        bewerking(),
        uren(),
        artikel("F.TEST.01", "Gewoon artikel"),
        artikel("F.TEST.02", "VVD oud artikel"),
        artikel("F.TEST.03", "Staat al op de lijst"),
        inkoop(),
        inkoop("90000002", "3010", besteld="N", ink=""),
        inkoop("90000003", "3012", besteld="N", ink="", omschrijving="Inzetharden 0,3mm"),
        inkoop("90000004", "3070", ontvangen="J", omschrijving="Elektrolytisch verzinken"),
        inkoop("90000007", "3011", omschrijving="Lager"),
    ]


BEKEND = [{"artikelnummer": "F.TEST.03", "omschrijving": "Oud", "kostprijs": 9.0},
          {"artikelnummer": "F.TEST.99", "omschrijving": "Niet meer in Bemet", "kostprijs": 1.0}]


def lees(regels=None, bekend=BEKEND, **kw):
    return ae.lees_app_export(xlsx(regels or voorbeeld(), **kw), bekend)


# ---------------- Lezen ----------------
@pytest.mark.parametrize("inline", [False, True])
def test_xlsx_lezen_met_gedeelde_en_inline_teksten(inline):
    per_soort = ae.lees_regels(xlsx(voorbeeld(), inline=inline))
    assert {s: len(r) for s, r in per_soort.items()} == {
        "ORDER": 6, "BEWERKING": 1, "UREN": 1, "ARTIKEL": 3, "INKOOP": 5}
    assert per_soort["ORDER"][0][4] == "F.TEST.01"


def test_orderpagina_alleen_f_en_s_met_status_8():
    data = lees()
    assert [o["ordernummer"] for o in data["orders"]] == ["90000001", "90000002"]
    assert data["orders"][0] == {
        "ordernummer": "90000001", "klant": "-", "artikelnummer": "F.TEST.01", "omschrijving": "Voorbeeld",
        "aantal": 10.0, "leverdatum": "2027-01-20", "invoerdatum": "2026-11-02", "statuscode": "8",
        "status": "Productiepapieren geprint", "productiestatus": "0 van 10 gereed"}
    assert data["orders"][1]["invoerdatum"] == ""


def test_orderhistorie_alleen_f_en_p_alle_statussen():
    nummers = {o["productienummer"] for o in lees()["orderhistorie"]}
    assert nummers == {"90000001", "90000003", "90000004", "90000006"}  # geen S en geen SP


def test_weekbezetting_zelfde_als_de_losse_export():
    assert lees()["weekbezetting"] == [{
        "status": "8", "projectnummer": "", "klant": "Klant Test", "productienummer": "90000001",
        "artikel": "F.TEST.01", "omschrijving": "Deksel", "startTheoretisch": "09-10-2026",
        "levDat": "16-10-2026", "startVolgend": "14-10-2026", "uren": 6.6667, "seriegrootte": 400.0,
        "plaats": "AFPERS", "cyclustijd": 1.5, "doorlooptijd": 3.0, "insteltijd": 0.0, "week": "2026-41"}]


def test_uren_op_twee_decimalen():
    assert lees()["geproduceerd"] == [{
        "mannummer": "001", "naam": "Operator Test", "bewerkingsplaats": "DR001", "jaarWeek": "2026-52",
        "datum": "21-12-2026", "uren": 3.93, "calculatienummer": "1234567"}]


def test_vervallen_op_vv_of_bewaarde_lijst_en_lijst_wordt_nooit_korter():
    data = lees()
    assert [a["artikelnummer"] for a in data["voorraad"]] == ["F.TEST.01"]
    assert data["voorraad"][0]["kostprijs"] == 1.2345
    assert [a["artikelnummer"] for a in data["voorraad_vervallen"]] == ["F.TEST.03", "F.TEST.99", "F.TEST.02"]
    assert data["voorraad_vervallen"][0]["kostprijs"] == 1.2345  # bijgewerkt
    assert data["voorraad_vervallen"][1] == BEKEND[1]  # niet in Bemet: blijft


def test_lege_bewaarde_lijst_geeft_geen_voorraad():
    data = lees(bekend=[])
    assert data["voorraad"] is None and data["voorraad_vervallen"] is None
    assert data["orders"]


def test_inkoop_zonder_niet_besteld_materiaal_en_zonder_3011():
    data = lees()
    assert [r["productienummer"] for r in data["inkoop"]] == ["90000001"]
    assert data["inkoop"][0]["ingevoerd"] == "2026-11-01"
    ub = data["uitbesteding"]
    assert [(r["productienummer"], r["besteld_ja"], r["open"]) for r in ub] == [
        ("90000004", True, False), ("90000003", False, True)]  # zonder inkoopnummer achteraan


def test_sleutel_uitbesteding_hangt_niet_van_de_volgorde_in_het_bestand_af():
    gelijk = [inkoop("90000009", "3012", ink=ink, omschrijving="Inductie harden", ingevoerd=d)
              for ink, d in (("", "2026-10-01"), ("2600002", "2026-12-01"), ("2600001", "2026-11-01"))]
    for volgorde in (gelijk, gelijk[::-1]):
        ub = lees(voorbeeld() + volgorde)["uitbesteding"]
        sleutels = {r["inkoopnummer"]: r["sleutel"] for r in ub if r["productienummer"] == "90000009"}
        assert sleutels == {"2600001": "90000009|Inductie harden", "2600002": "90000009|Inductie harden|2",
                            "": "90000009|Inductie harden|3"}


def test_assemblage_alleen_p_en_sp():
    data = lees()
    open_ = data["assemblage"][0]
    assert (open_["productienummer"], open_["nog"], open_["gemaakt"], open_["pm_tws"]) == (
        "90000004", 6, 4, "TWS.10,08 | 10 kΩ")
    assert open_["productie_gereed"] == "2027-01-15"
    assert {o["artikelnummer"] for o in data["assemblage"]} == {"P.GW80.TEST", "P.GW80.OUD"}
    assert {a["productienummer"] for a in data["assemblage_afgehandeld"]} == {"90000005/001", "90000006"}


def test_splitsen_van_calculatie_csv_verandert_niets():
    kop = ";".join(assemblage.KOLOMMEN)
    tekst = kop + "\n7;P.GW80.T;GW;0;15-01-2027;Klant Test;P1;90000001;20-01-2027;3\n"
    assert assemblage.lees_calculatie_csv(tekst) == assemblage.calculatie_uit_rijen(assemblage._lees_regels(tekst))


# ---------------- Controles: bij een fout niets bewaren ----------------
def _zonder(soort):
    return [r for r in voorbeeld() if r[0] != soort]


@pytest.mark.parametrize("inhoud", [
    *[xlsx(_zonder(soort)) for soort in ae.SOORTEN],                   # onderdeel ontbreekt
    xlsx(voorbeeld() + [regel("ANDERS", "1")]),                        # onbekende soort
    xlsx(voorbeeld() + [["UREN", "a|b"]]),                             # geen 21 velden
    xlsx(voorbeeld() + [uren()[:-1] + ["a|b|c|d"]]),                   # te veel velden
    xlsx([r for r in voorbeeld() if not (r[0] == "ORDER" and "|8|" in r[1])]),  # lege orderlijst
    xlsx(voorbeeld() + [bewerking(uren="1,5")]),                       # getal met komma
    xlsx(voorbeeld() + [uren(datum="21-12-2026")]),                    # datum andersom
    xlsx(voorbeeld() + [uren(week="")]),                               # uren zonder week
    b"geen xlsx",
], ids=lambda _: "fout")
def test_fout_in_bestand_geeft_melding(inhoud):
    with pytest.raises(ValueError):
        ae.lees_app_export(inhoud, BEKEND)


def test_waarschuwing_bij_oude_weekbezetting():
    assert ae.waarschuwing_oud(dt.date(2026, 12, 28), dt.date(2026, 12, 30)) == ""
    assert "Verversen" in ae.waarschuwing_oud(dt.date(2026, 12, 27), dt.date(2026, 12, 30))
    assert "Verversen" in ae.waarschuwing_oud(None)
    assert lees()["gewijzigd"] == VANDAAG


# ---------------- auto_import.py ----------------
class NepClient(NepSupabase):
    auth = SimpleNamespace(sign_in_with_password=lambda *_: None, sign_out=lambda: None)


OUDE_WEKEN = [{"jaarWeek": "2026-40", "uren": 1.0}, {"jaarWeek": "2026-52", "uren": 99.0}]


def nep_db(bekend=BEKEND):
    return NepClient({"gegevens": [{"naam": "voorraad_vervallen", "data": list(bekend)},
                                   {"naam": "geproduceerd", "data": OUDE_WEKEN}]})


def gegevens(sb):
    return {r["naam"]: r["data"] for r in sb.tabellen["gegevens"]}


@pytest.fixture
def map_(tmp_path, monkeypatch):
    """Een lege datamap met nep-secrets; main() praat alleen met de nep-database."""
    monkeypatch.setattr(auto_import, "DATAMAP", tmp_path)
    monkeypatch.setattr(auto_import, "STANDBESTAND", tmp_path / "stand.json")
    monkeypatch.setattr(auto_import, "LOGBESTAND", tmp_path / "log.txt")
    geheim = tmp_path / "secrets.toml"
    geheim.write_text('SUPABASE_URL="x"\nSUPABASE_KEY="x"\nBEHEERDER_EMAIL="x"\nBEHEERDER_WACHTWOORD="x"\n')
    monkeypatch.setattr(auto_import, "SECRETS", geheim)
    monkeypatch.setattr(auto_import, "melding_overgeslagen", lambda *_: None)
    monkeypatch.setattr(auto_import.sys, "argv", ["auto_import.py"])
    return tmp_path


def start(monkeypatch, sb, stand):
    monkeypatch.setattr(auto_import, "create_client", lambda *_: sb)
    monkeypatch.setattr(auto_import, "APP_EXPORT_STAND", stand)
    return auto_import.main()


def logboek(map_):
    return (map_ / "log.txt").read_text(encoding="utf-8")


def zet_losse_voorraad(map_):
    tekst = "Artikel nummer    Artikel Omschrijving    Voorraad\nF.OUD.01          Oude voorraad           1\n"
    (map_ / "LM_MAT.txt").write_text(tekst, encoding="utf-8")


def test_standaard_staat_op_proef():
    assert auto_import.APP_EXPORT_STAND == "PROEF"
    assert auto_import.APP_EXPORT_ASSEMBLAGE is False


def test_proef_schrijft_niets_en_logt_geen_namen(map_, monkeypatch):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    zet_losse_voorraad(map_)
    (map_ / "ander.xlsx").write_bytes(b"wordt genegeerd")
    sb = nep_db()
    voor = {r["naam"] for r in sb.tabellen["gegevens"]}
    assert start(monkeypatch, sb, "PROEF") == 0
    # Alleen het losse bestand is bewaard
    assert set(sb.tabellen) == {"gegevens"}
    assert {r["naam"] for r in sb.tabellen["gegevens"]} == voor | {"voorraad"}
    assert gegevens(sb)["voorraad"][0]["artikelnummer"] == "F.OUD.01"
    tekst = logboek(map_)
    assert "voorraad: los 1, APP_EXPORT 1" in tekst and "ander.xlsx" not in tekst
    assert "Klant Test" not in tekst and "Operator Test" not in tekst and "1.2345" not in tekst


def test_echt_bewaart_en_slaat_losse_bestanden_over(map_, monkeypatch):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    zet_losse_voorraad(map_)
    sb = nep_db()
    assert start(monkeypatch, sb, "ECHT") == 0
    bewaard = gegevens(sb)
    assert [a["artikelnummer"] for a in bewaard["voorraad"]] == ["F.TEST.01"]
    assert len(bewaard["voorraad_vervallen"]) == 3
    assert len(bewaard["orders"]) == 2 and bewaard["weekbezetting"] and bewaard["routes"]
    assert [r["uren"] for r in bewaard["geproduceerd"]] == [1.0, 3.93]  # week 52 vervangen, 40 blijft
    assert "assemblage" not in bewaard  # nog niet besloten
    for tabel in ("orderhistorie", "inkoop_levertijden", "uitbesteding", "invoerdatums"):
        assert sb.tabellen[tabel]
    assert "LM_MAT.txt: vervangen door APP_EXPORT.xlsx" in logboek(map_)

    # Niet veranderd: de volgende keer overgeslagen
    assert start(monkeypatch, sb, "ECHT") == 0
    assert "APP_EXPORT.xlsx: niet veranderd" in logboek(map_)


def test_na_proef_wordt_hetzelfde_bestand_echt_alsnog_bewaard(map_, monkeypatch):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    sb = nep_db()
    start(monkeypatch, sb, "PROEF")
    assert "orders" not in gegevens(sb)
    start(monkeypatch, sb, "ECHT")
    assert gegevens(sb)["orders"]


def test_assemblage_mee_als_de_schakelaar_aan_staat(map_, monkeypatch):
    monkeypatch.setattr(auto_import, "APP_EXPORT_ASSEMBLAGE", True)
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    sb = nep_db()
    start(monkeypatch, sb, "ECHT")
    assert gegevens(sb)["assemblage"] and gegevens(sb)["assemblage_afgehandeld"]


def test_echt_met_fout_in_bestand_bewaart_niets(map_, monkeypatch):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(_zonder("UREN")))
    zet_losse_voorraad(map_)
    sb = nep_db()
    voor = gegevens(sb)
    assert start(monkeypatch, sb, "ECHT") == 1
    assert gegevens(sb) == voor and set(sb.tabellen) == {"gegevens"}
    assert "onderdeel ontbreekt: UREN" in logboek(map_) and "niets bewaard" in logboek(map_)


def test_echt_met_lege_vervallenlijst_bewaart_geen_voorraad(map_, monkeypatch):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    sb = nep_db(bekend=[])
    assert start(monkeypatch, sb, "ECHT") == 1
    assert "voorraad" not in gegevens(sb) and gegevens(sb)["voorraad_vervallen"] == []
    assert gegevens(sb)["orders"]
    assert "lijst met vervallen artikelen" in logboek(map_)
    assert "APP_EXPORT.xlsx" not in (map_ / "stand.json").read_text()  # volgende keer opnieuw


def test_echt_zonder_app_export_blijven_losse_bestanden_overgeslagen(map_, monkeypatch):
    zet_losse_voorraad(map_)
    sb = nep_db()
    assert start(monkeypatch, sb, "ECHT") == 1
    assert "voorraad" not in gegevens(sb)
    assert "APP_EXPORT.xlsx ontbreekt" in logboek(map_)
    # Terug naar PROEF: het overgeslagen oude bestand komt niet alsnog binnen
    assert start(monkeypatch, sb, "PROEF") == 0
    assert "voorraad" not in gegevens(sb)


def test_echt_weigert_app_export_dat_ouder_is_dan_een_los_bestand(map_, monkeypatch):
    pad = map_ / "APP_EXPORT.xlsx"
    pad.write_bytes(xlsx(voorbeeld()))
    zet_losse_voorraad(map_)
    oud = pad.stat().st_mtime - 3 * 24 * 3600
    os.utime(pad, (oud, oud))
    sb = nep_db()
    voor = gegevens(sb)
    assert start(monkeypatch, sb, "ECHT") == 1
    assert gegevens(sb) == voor
    assert "is ouder dan LM_MAT.txt" in logboek(map_)


@pytest.mark.parametrize("naam", ["orders", "weekbezetting", "voorraad"])
def test_echt_weigert_veel_kleiner_bestand(map_, monkeypatch, naam):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    sb = nep_db()
    sb.tabellen["gegevens"].append({"naam": naam, "data": [{}] * 10})
    voor = gegevens(sb)
    assert start(monkeypatch, sb, "ECHT") == 1
    assert gegevens(sb) == voor and set(sb.tabellen) == {"gegevens"}
    assert "niet compleet" in logboek(map_)


def test_precies_de_helft_mag(map_, monkeypatch):
    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    sb = nep_db()
    sb.tabellen["gegevens"].append({"naam": "orders", "data": [{}] * 4})
    assert start(monkeypatch, sb, "ECHT") == 0


def test_echt_sluit_oude_open_uitbesteding(map_, monkeypatch):
    def rij(sleutel, nummer):
        return {"sleutel": sleutel, "productienummer": nummer, "open": True}

    (map_ / "APP_EXPORT.xlsx").write_bytes(xlsx(voorbeeld()))
    sb = nep_db()
    sb.tabellen["uitbesteding"] = [rij("90000003|Inzetharden 0,3mm|2", "90000003"),
                                   rij("90000099|Andere order", "90000099")]
    assert start(monkeypatch, sb, "ECHT") == 0
    open_ = {r["sleutel"] for r in sb.tabellen["uitbesteding"] if r["open"]}
    assert open_ == {"90000003|Inzetharden 0,3mm", "90000099|Andere order"}


def test_vergelijk_geeft_alleen_aantallen():
    oud = [{"artikelnummer": "A", "voorraad": 1.0}, {"artikelnummer": "B", "voorraad": 2.0}]
    nieuw = [{"artikelnummer": "A", "voorraad": 3.0}, {"artikelnummer": "C", "voorraad": 2.0}]
    assert ae.vergelijk("voorraad", oud, nieuw) == (
        "los 2, APP_EXPORT 2; gelijk 0, anders 1, alleen los 1, alleen APP_EXPORT 1 (verschil in: voorraad 1x)")