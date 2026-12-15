"""Alleen-lezen viewer van de plattegrond voor de hub (utils/hub_viewer.py)."""
from datetime import datetime
import re
import unittest

from utils.hub_viewer import CONTRACT_VERSION, PLATTEGROND, bouw_plattegrond
from utils.plattegrond_tekening import bovenaanzicht

NU = datetime(2026, 12, 14, 10)


def bouw(**tabellen):
    return bouw_plattegrond(
        {"voorraad": {"data": [{"artikelnummer": "VB-1", "omschrijving": "Gietdeel"}], "bijgewerkt": "2026-12-14T08:00:00Z"}},
        tabellen,
    )


class HubViewerTests(unittest.TestCase):
    def test_lege_plattegrond_heeft_weergaven_en_klikbare_onderdelen(self):
        uit = bouw()
        self.assertEqual(uit["contract_version"], CONTRACT_VERSION)
        self.assertEqual(uit["views"][0]["key"], PLATTEGROND)
        self.assertIn("rek:VSA", [w["key"] for w in uit["views"]])
        self.assertEqual(uit["items"]["rek:VSA"]["view"], "rek:VSA")
        self.assertIn("machine:Habrama", uit["items"])
        self.assertEqual(uit["items"]["loc:VSA-01-1"]["lines"], ["Deze plek is leeg."])

    def test_plek_toont_wat_er_ligt_met_omschrijving(self):
        uit = bouw(verspaning_dragers=[
            {"id": 2, "locatie": "VSA-01-1", "soort": "pallet", "artikelnummer": "VB-1", "po_nummer": "", "aantal": 1},
        ], verspaning_bundels=[
            {"id": 1, "locatie": "VSA-01-1", "materiaalsoort": "C45", "diameter": 60, "lengte": 6000, "aantal": 12},
        ])
        regels = uit["items"]["loc:VSA-01-1"]["lines"]
        self.assertTrue(regels[0].startswith("Materiaal: Ø60 C45"))
        self.assertEqual(regels[1], "Pallet: 1 pallet · art. VB-1 (Gietdeel)")

    def test_geen_acties_alleen_informatie(self):
        for info in bouw()["items"].values():
            self.assertLessEqual(set(info), {"title", "subtitle", "lines", "view", "status"})
            self.assertIn(info.get("status"), (None, "production", "fault", "idle", "maintenance", "unknown"))

    def test_ontbrekende_tabellen_worden_gemeld(self):
        uit = bouw_plattegrond({}, {}, ontbreekt=["verspaning_dragers"])
        self.assertEqual(uit["missing"], ["verspaning_dragers"])

    def test_weergave_per_machinegroep_toont_alleen_die_groep_klikbaar(self):
        uit = bouw()
        weergaven = {w["key"]: w["svg"] for w in uit["views"]}
        self.assertTrue({f"groep:{g}" for g in "abcdef"} <= set(weergaven))
        self.assertEqual(uit["items"]["groep:c"]["view"], "groep:c")
        frezen = set(re.findall(r'data-kies="((?:machine|robot):[^"]+)"', weergaven["groep:c"]))
        self.assertEqual(frezen, {"machine:H50-1", "machine:H50-2", "machine:H50-3", "machine:HEC500D 2",
                                  "robot:KUKA-H50-1"})
        self.assertNotIn('viewBox="0 0 1500 690"', weergaven["groep:c"])

    def test_groep_eindigt_op_de_stippellijn(self):
        frezen = bovenaanzicht({}, hub=True, groep="C")
        # zone Frezen: x 628 + 500, y 16, 356 x 358; rand = halve lijndikte
        self.assertIn('viewBox="1126.7 14.7 358.6 360.6"', frezen)
        overig = bovenaanzicht({}, hub=True, groep="F")
        self.assertIn('viewBox="1239.7 299.7 233.6 72.6"', overig)
        self.assertNotIn("stroke-dasharray=\"8 5\"", bovenaanzicht({}, hub=True).split("WAS002")[1][:400])

    def test_robot_status_nog_onbekend(self):
        items = bouw()["items"]
        self.assertEqual(items["robot:KUKA-P90"]["status"], "unknown")
        self.assertEqual(items["robot:KUKA-H50-1"]["status"], "idle")
        self.assertIn("robot:UR10-Sprint 65-2", items)

    def test_machine_toont_planning_en_status(self):
        planning = [
            {"productienummer": "100", "plaats": "FR001", "week": "2026-51", "uren": 2.5, "artikel": "A1"},
            {"productienummer": "101", "plaats": "FR001", "week": "2026-52", "uren": 4},
            {"productienummer": "200", "plaats": "FR002", "week": "2026-51", "uren": 1},
        ]
        uit = bouw_plattegrond(
            {"voorraad": None, "weekbezetting": {"data": planning}},
            {"order_starts": [{"productieordernr": "100", "bewerkingsplaats": "FR001", "machine": "FR001",
                               "gestart_op": "2026-12-14T07:00:00Z", "gestopt_op": None}],
             "storingen": [{"bewerkingsplaats": "FR002", "machine": "FR002", "soort": "Storing",
                            "status": "Open", "start_tijd": "2026-12-14T08:00:00Z", "eind_tijd": None}]},
            nu=NU,
        )
        h50 = uit["items"]["machine:H50-1"]
        self.assertEqual(h50["status"], "production")
        self.assertTrue(any(r.startswith("Nu: order 100 · A1") for r in h50["lines"]))
        self.assertIn("week 2026-52 · order 101 · 4 u", h50["lines"])
        self.assertEqual(uit["items"]["machine:H50-2"]["status"], "fault")
        self.assertEqual(uit["items"]["machine:H50-3"]["status"], "idle")

    def test_zonder_weekbezetting_geen_planning(self):
        uit = bouw()
        self.assertNotIn("status", uit["items"]["machine:P90"])
        self.assertIn("Planning niet beschikbaar (weekbezetting niet gelezen).", uit["items"]["machine:P90"]["lines"])

    def test_app_tekening_zonder_hub_blijft_gelijk(self):
        svg = bovenaanzicht({})
        self.assertNotIn("robot:", svg)
        self.assertNotIn("groep:", svg)
        self.assertIn('viewBox="0 0 1500 690"', svg)


if __name__ == "__main__":
    unittest.main()
