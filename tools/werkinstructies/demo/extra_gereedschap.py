"""Verzonnen gereedschapstests, leveranciers, catalogus en parameters voor de werkinstructies."""
import datetime as dt

VANDAAG = dt.date.today()

LEV = ["Voorbeeld Tools BV", "Demo Snijtechniek", "Proef Carbide"]


def _test(nr, dagen, **velden):
    basis = {"id": nr, "datum": (VANDAAG - dt.timedelta(days=dagen)).isoformat(),
             "aangemaakt": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dagen)).isoformat(),
             "ingevoerd_door": "beheerder@voorbeeld.nl", "operator": "Jan Voorbeeld",
             "verkoper": "Vera Verkoper", "standtijd_eenheid": "stuks", "aantal_snijkanten": 4,
             "parameters": {}, "fotos": [], "snedes": None, "is_benchmark": False,
             "benchmark_id": None, "materiaal": "C45", "opmerkingen": None, "barcode": None,
             "houder": None, "omschrijving": None, "seriegrootte": None, "cyclustijd_sec": None}
    return {**basis, **velden}


def _draai(nr, dagen, art, lev, code, vc, f, d, lengte, stand, prijs, plaats="DR0042", machine="Sprint 65-3",
           soort="Voordraaien", **extra):
    return _test(nr, dagen, bewerking="Draaien", soort_bewerking=soort, artikelnummer=art, leverancier=lev,
                 gereedschap=code, gereedschap_type="Wisselplaat", bewerkingsplaats=machine, vc=vc,
                 voeding_f=f, snedediepte_ap=2.0, diameter=d, snijlengte=lengte, standtijd=stand, prijs=prijs,
                 **extra)


def _frees(nr, dagen, art, lev, code, vc, fz, stand, prijs, soort="Voorfrezen", **extra):
    return _test(nr, dagen, bewerking="Frezen", soort_bewerking=soort, artikelnummer=art, leverancier=lev,
                 gereedschap=code, gereedschap_type="VHM frees", bewerkingsplaats="FR003", vc=vc, voeding_fz=fz,
                 aantal_tanden=4, diameter=16.0, snedediepte_ap=3.0, snedebreedte_ae=8.0, snijlengte=200.0,
                 standtijd=stand, prijs=prijs, aantal_snijkanten=1, **extra)


def _vertand(nr, dagen, art, lev, code, vc, stand, prijs, plaats, **extra):
    return _test(nr, dagen, bewerking="Vertanden", soort_bewerking="Afwikkelen", artikelnummer=art,
                 leverancier=lev, gereedschap=code, gereedschap_type="Wisselplaat", bewerkingsplaats=plaats,
                 vertand_product="Tandwiel", vc=vc, voeding_fz=0.08, aantal_tanden=12, diameter=63.0,
                 snedediepte_ap=4.5, snijlengte=30.0, standtijd=stand, prijs=prijs, aantal_snijkanten=1, **extra)


T, S, P = LEV
CNMG, WNMG = "CNMG 120408-VB", "WNMG 080408-DS"

TESTS = [
    # F.1001.10: huidig gereedschap (benchmark) met twee vergeleken tests
    _draai(9001, 60, "F.1001.10", T, CNMG, 200.0, 0.25, 40.0, 120.0, 50.0, 10.0, is_benchmark=True,
           houder="PCLNR 2525M12", omschrijving="Voorbeeld wisselplaat staal", seriegrootte=120,
           cyclustijd_sec=90.0, parameters={"Koelmiddeldruk": "20"},
           opmerkingen="Huidig gereedschap. Voorbeeld."),
    _draai(9002, 6, "F.1001.10", S, WNMG, 240.0, 0.25, 40.0, 120.0, 100.0, 14.0, benchmark_id=9001,
           houder="PWLNR 2525M08", omschrijving="Voorbeeld wisselplaat", seriegrootte=120, cyclustijd_sec=84.0,
           parameters={"Koelmiddeldruk": "20"}, opmerkingen="Mooie korte spaan, weinig slijtage. Voorbeeld."),
    _draai(9003, 20, "F.1001.10", P, "CNMG 120408-PC", 180.0, 0.25, 40.0, 120.0, 40.0, 9.0, benchmark_id=9001,
           operator="Piet Voorbeeld", seriegrootte=120),
    _vertand(9004, 55, "F.1001.10", T, "VB-AFW M3", 120.0, 200.0, 48.0, "VT002", is_benchmark=True,
             seriegrootte=150),
    # F.1002.10
    _draai(9005, 50, "F.1002.10", T, CNMG, 200.0, 0.25, 60.0, 80.0, 60.0, 10.0, machine="DR004",
           is_benchmark=True),
    _vertand(9006, 45, "F.1002.10", S, "DS-AFW M2", 130.0, 250.0, 60.0, "VT004", is_benchmark=True),
    # F.1003.10
    _draai(9007, 40, "F.1003.10", S, WNMG, 220.0, 0.2, 55.0, 90.0, 40.0, 14.0, machine="Star SR38-1",
           is_benchmark=True),
    # F.1004.10: frezen, benchmark en een vergeleken test
    _frees(9008, 35, "F.1004.10", P, "PC-EM16-4", 180.0, 0.05, 150.0, 45.0, is_benchmark=True,
           seriegrootte=60, parameters={"Uitsteeklengte": "45"}),
    _frees(9009, 8, "F.1004.10", T, "VB-EM16-4", 200.0, 0.05, 140.0, 62.0, benchmark_id=9008,
           seriegrootte=60, operator="Kees Voorbeeld"),
    _frees(9010, 30, "F.1005.10", P, "PC-EM16-4", 170.0, 0.05, 160.0, 45.0, is_benchmark=True),
    # F.1006.10: een benchmark zonder standtijd (geeft de waarschuwing op Gereedschapskosten)
    _draai(9011, 25, "F.1006.10", T, CNMG, 210.0, 0.2, 30.0, 45.0, 200.0, 10.0, machine="Star SR38-2",
           is_benchmark=True),
    _draai(9012, 24, "F.1006.10", S, "DS-BOOR 8,5", 90.0, 0.12, 8.5, 25.0, None, 38.0, machine="Star SR38-2",
           soort="Boren", is_benchmark=True),
    _draai(9013, 15, "F.1007.10", P, "CNMG 120408-PC", 190.0, 0.25, 35.0, 110.0, 70.0, 9.0,
           is_benchmark=True),
    # Losse test zonder benchmark
    _draai(9014, 3, "F.1008.10", S, WNMG, 230.0, 0.22, 25.0, 60.0, 90.0, 14.0, machine="DR001",
           operator="Anna Voorbeeld"),
]

CATALOGUS = [{"id": 9100 + i, "leverancier": lev, "code": code, "omschrijving": oms, "prijs": prijs,
              "ean": ean, "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat()}
             for i, (lev, code, oms, prijs, ean) in enumerate([
                 (T, CNMG, "Voorbeeld wisselplaat staal", 10.0, "2000000000011"),
                 (S, WNMG, "Voorbeeld wisselplaat", 14.0, "2000000000028"),
                 (S, "DS-BOOR 8,5", "Voorbeeld boor 8,5 mm", 38.0, "2000000000035"),
                 (P, "PC-EM16-4", "Voorbeeld frees 16 mm", 45.0, "2000000000042"),
             ])]


def tabellen():
    return {
        "gereedschap_testen": TESTS,
        "leveranciers": [{"id": 9200 + i, "naam": n, "logo_pad": None} for i, n in enumerate(LEV)],
        "gereedschap_catalogus": CATALOGUS,
        "gereedschap_parameters": [
            {"id": 9300, "bewerking": "Draaien", "naam": "Koelmiddeldruk", "eenheid": "bar", "volgorde": 1},
            {"id": 9301, "bewerking": "Frezen", "naam": "Uitsteeklengte", "eenheid": "mm", "volgorde": 1},
        ],
    }
