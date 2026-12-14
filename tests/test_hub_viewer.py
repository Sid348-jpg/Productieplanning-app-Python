"""Alleen-lezen viewer van de plattegrond voor de hub (utils/hub_viewer.py)."""
import unittest

from utils.hub_viewer import CONTRACT_VERSION, PLATTEGROND, bouw_plattegrond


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
            self.assertLessEqual(set(info), {"title", "subtitle", "lines", "view"})

    def test_ontbrekende_tabellen_worden_gemeld(self):
        uit = bouw_plattegrond({}, {}, ontbreekt=["verspaning_dragers"])
        self.assertEqual(uit["missing"], ["verspaning_dragers"])


if __name__ == "__main__":
    unittest.main()
