import unittest
from datetime import datetime

from data.onderhoud import GROEN, ONDERHOUD_MACHINES, ROOD
from utils.hub_summary import (
    GEGEVENS_NAMEN,
    ONDERHOUD_TABELLEN,
    PRIO_TABEL,
    STATUS_TABELLEN,
    GEREED,
    IN_PRODUCTIE,
    GEPLAND,
    ONDERHOUD,
    STORING,
    build_hub_summary,
    calculate_status_rows,
)


def gegevens(**values):
    return {
        name: {"data": values.get(name, []), "bijgewerkt": "2026-11-30T10:00:00Z"}
        for name in GEGEVENS_NAMEN
    }


def tabellen(**values):
    return {
        name: values.get(name, [])
        for name in STATUS_TABELLEN + ONDERHOUD_TABELLEN + (PRIO_TABEL,)
    }


class HubSummaryTests(unittest.TestCase):
    def test_milling_codes_use_current_mapping_for_capacity_and_status(self):
        planning = [
            {"productienummer": str(i), "plaats": code, "week": "2026-50", "uren": 1}
            for i, code in enumerate(("FR001", "FR002", "FR003", "FR004", "FR005"), 1)
        ]
        result = build_hub_summary(
            gegevens(weekbezetting=planning),
            tabellen(storingen=[{
                "bewerkingsplaats": "FR003", "machine": "FR003",
                "soort": "Storing", "status": "Actief",
                "start_tijd": "2026-12-07T06:00:00Z", "eind_tijd": None,
            }]),
            datetime(2026, 12, 7, 12),
        )
        milling = next(row for row in result["production"]["capacity"]["groups"]
                       if row["name"] == "C - Frezen")
        self.assertEqual(milling["capacity"], 300)
        self.assertEqual(milling["weeks"][0]["hours"], 5)
        rows = calculate_status_rows(planning, [], [{
            "bewerkingsplaats": "FR003", "machine": "FR003",
            "soort": "Storing", "status": "Actief",
            "start_tijd": "2026-12-07T06:00:00Z", "eind_tijd": None,
        }], [], [], datetime(2026, 12, 7, 12))
        self.assertEqual([row["app_status"] for row in rows],
                         [GEPLAND, GEPLAND, STORING, GEPLAND, GEPLAND])

    def test_capacity_groups_backlog_future_and_reserve_hours(self):
        result = build_hub_summary(
            gegevens(weekbezetting=[
                {"productienummer": "1", "plaats": "DR003", "week": "2026-48", "uren": 10},
                {"productienummer": "2", "plaats": "DR0041", "week": "2026-49", "uren": 20},
                {"productienummer": "3", "plaats": "FR001", "week": "2027-01", "uren": 5},
                {"productienummer": "4", "plaats": "UNKNOWN", "week": "2026-50", "uren": 7},
                {"productienummer": "5", "plaats": "DR003", "week": "2027-04", "uren": 99},
            ]),
            tabellen(),
            datetime(2026, 11, 30, 12),
        )
        capacity = result["production"]["capacity"]
        self.assertEqual(capacity["weeks"], [
            "2026-49", "2026-50", "2026-51", "2026-52",
            "2026-53", "2027-01", "2027-02",
        ])
        groups = {row["name"]: row for row in capacity["groups"]}
        self.assertEqual(groups["A - Draaien"]["capacity"], 320)
        self.assertEqual(groups["A - Draaien"]["backlog"], 10)
        self.assertEqual(groups["A - Draaien"]["weeks"][0]["hours"], 20)
        self.assertEqual(groups["C - Frezen"]["weeks"][5]["hours"], 5)
        self.assertEqual(groups["Zonder groep"]["weeks"][1]["hours"], 7)
        self.assertEqual(groups["A - Draaien"]["weeks"][0]["available"], 320)

    def test_capacity_deducts_overlapping_partial_machine_downtime_once(self):
        result = build_hub_summary(
            gegevens(weekbezetting=[
                {"productienummer": "1", "plaats": "DR0042", "week": "2026-49", "uren": 40}
            ]),
            tabellen(storingen=[
                {
                    "bewerkingsplaats": "DR0042", "machine": "Sprint 65-2",
                    "soort": "Onderhoud", "status": "Opgelost",
                    "start_tijd": "2026-11-29T23:00:00Z",
                    "eind_tijd": "2026-12-06T23:00:00Z",
                },
                {
                    "bewerkingsplaats": "DR0042", "machine": "Sprint 65-2",
                    "soort": "Storing", "status": "Actief",
                    "start_tijd": "2026-11-30T06:00:00Z",
                    "eind_tijd": "2026-11-30T10:00:00Z",
                },
            ]),
            datetime(2026, 11, 30, 12),
        )
        group = next(row for row in result["production"]["capacity"]["groups"]
                     if row["name"] == "A - Draaien")
        self.assertAlmostEqual(group["weeks"][0]["available"], 260)
        self.assertEqual(group["weeks"][0]["hours"], 40)

    def test_empty_planning_returns_no_status_rows(self):
        self.assertEqual(calculate_status_rows([], [], [], [], []), [])

    def test_missing_and_empty_sources_are_distinct(self):
        missing = build_hub_summary(
            {"voorraad": {"data": [], "bijgewerkt": None}},
            tabellen(),
            datetime(2026, 11, 30, 12),
        )
        self.assertEqual(missing["state"], "missing")
        self.assertEqual(missing["sources"]["orders"]["state"], "missing")

        empty = build_hub_summary(
            gegevens(), tabellen(), datetime(2026, 11, 30, 12)
        )
        self.assertEqual(empty["state"], "ready")
        self.assertEqual(empty["stock"]["state"], "empty")
        self.assertEqual(empty["stock"]["article_count"], 0)

    def test_stock_summary_uses_app_minimum_rule(self):
        result = build_hub_summary(
            gegevens(
                voorraad=[
                    {"minimum": "1.000,00", "voorraad": "999"},
                    {"minimum": "0", "voorraad": "0"},
                    {"minimum": "4", "voorraad": "4"},
                ]
            ),
            tabellen(),
            datetime(2026, 11, 30, 12),
        )
        self.assertEqual(result["stock"]["article_count"], 3)
        self.assertEqual(result["stock"]["below_minimum_count"], 1)

    def test_stock_articles_include_only_requested_fields_and_availability(self):
        result = build_hub_summary(
            gegevens(voorraad=[
                {
                    "artikelnummer": "A1", "omschrijving": "Part A",
                    "voorraad": 12, "reserveringen": 15, "minimum": 5,
                    "kostprijs": 123.45, "internal_note": "private",
                },
                {
                    "artikelnummer": "B2", "omschrijving": "Part B",
                    "voorraad": "bad", "reserveringen": None, "minimum": "inf",
                },
            ]),
            tabellen(),
            datetime(2026, 11, 30, 12),
        )
        self.assertEqual(result["stock"]["articles"], [
            {
                "number": "A1", "description": "Part A", "stock": 12.0,
                "reservations": 15.0, "available": -3.0, "minimum": 5.0,
            },
            {
                "number": "B2", "description": "Part B", "stock": 0.0,
                "reservations": 0.0, "available": 0.0, "minimum": 0.0,
            },
        ])

    def test_stock_rejects_nonfinite_availability(self):
        with self.assertRaisesRegex(ValueError, "Invalid stock availability"):
            build_hub_summary(
                gegevens(voorraad=[{"voorraad": 1e308, "reserveringen": -1e308}]),
                tabellen(),
                datetime(2026, 11, 30, 12),
            )

    def test_production_statuses_use_order_state_and_completion(self):
        result = build_hub_summary(
            gegevens(
                weekbezetting=[
                    {
                        "productienummer": "1001",
                        "plaats": "DR0041",
                        "week": "2026-49",
                        "uren": 2.5,
                    },
                    {
                        "productienummer": "1002",
                        "plaats": "FR003",
                        "week": "2026-49",
                        "uren": 1.5,
                    },
                ]
            ),
            tabellen(
                order_starts=[
                    {
                        "productieordernr": "1001",
                        "bewerkingsplaats": "DR0041",
                        "gestart_op": "2026-11-30T09:00:00Z",
                        "gestopt_op": None,
                    }
                ],
                afkeur_registraties=[
                    {
                        "productieordernr": "1002",
                        "bewerkingsplaats": "FR003",
                        "gereed": True,
                    }
                ],
            ),
            datetime(2026, 11, 30, 12),
        )
        self.assertEqual(
            result["production"]["status_counts"][IN_PRODUCTIE], 1
        )
        self.assertEqual(result["production"]["status_counts"][GEREED], 1)
        self.assertEqual(result["production"]["hours_by_week"]["2026-49"], 4.0)

    def test_statuses_match_machine_downtime_and_schedule_maintenance(self):
        now = datetime(2026, 11, 30, 12)
        rows = calculate_status_rows(
            [
                {"productienummer": "2001", "plaats": "DR0042", "week": "2026-49"},
                {"productienummer": "2002", "plaats": "DR0042", "week": "2026-49"},
                {"productienummer": "2003", "plaats": "DR0042", "week": "2026-49"},
                {"productienummer": "2004", "plaats": "FR003", "week": "2026-49"},
                {"productienummer": "2005", "plaats": "FR020", "week": "2026-49"},
            ],
            [
                {
                    "productieordernr": "2002",
                    "bewerkingsplaats": "DR0042",
                    "gestart_op": "2026-11-30T09:00:00Z",
                    "gestopt_op": None,
                    "machine": "Sprint 65-2",
                },
                {
                    "productieordernr": "2003",
                    "bewerkingsplaats": "DR0042",
                    "gestart_op": "2026-11-30T09:00:00Z",
                    "gestopt_op": None,
                    "machine": "Sprint 65-3",
                },
            ],
            [
                {
                    "bewerkingsplaats": "DR0042",
                    "machine": "Sprint 65-2",
                    "soort": "Storing",
                    "status": "Actief",
                    "start_tijd": "2026-11-30T08:00:00Z",
                    "eind_tijd": None,
                },
                {
                    "bewerkingsplaats": "FR003",
                    "soort": "Storing",
                    "status": "Actief",
                    "start_tijd": "2026-11-30T08:00:00Z",
                    "eind_tijd": None,
                },
                {
                    "bewerkingsplaats": "FR020",
                    "soort": "Onderhoud",
                    "status": "Gepland",
                    "start_tijd": "2026-12-01T08:00:00Z",
                    "eind_tijd": "2026-12-01T10:00:00Z",
                },
            ],
            [],
            [],
            now,
        )
        self.assertEqual([row["app_status"] for row in rows], [
            GEPLAND, STORING, IN_PRODUCTIE, STORING, ONDERHOUD
        ])

    def test_moved_operation_uses_current_place_for_live_status(self):
        rows = calculate_status_rows(
            [{"productienummer": "3001", "plaats": "FR010", "week": "2026-49"}],
            [
                {
                    "productieordernr": "3001",
                    "bewerkingsplaats": "FR011",
                    "gestart_op": "2026-11-30T09:00:00Z",
                    "gestopt_op": None,
                    "machine": "FR011",
                }
            ],
            [],
            [
                {
                    "id": 1,
                    "productieordernr": "3001",
                    "van_plaats": "FR010",
                    "naar_plaats": "FR011",
                }
            ],
            [],
            datetime(2026, 11, 30, 12),
        )
        self.assertEqual(rows[0]["plaats"], "FR011")
        self.assertEqual(rows[0]["app_status"], IN_PRODUCTIE)

    def test_pandas_style_null_start_fields_remain_in_production(self):
        rows = calculate_status_rows(
            [{"productienummer": "4001", "plaats": "FR020", "week": "2026-49"}],
            [
                {
                    "productieordernr": "4001",
                    "bewerkingsplaats": "FR020",
                    "gestart_op": "2026-11-30T09:00:00Z",
                    "gestopt_op": float("nan"),
                    "machine": float("nan"),
                }
            ],
            [],
            [],
            [],
            datetime(2026, 11, 30, 12),
        )
        self.assertEqual(rows[0]["app_status"], IN_PRODUCTIE)

    def test_maintenance_uses_latest_check_in_current_week(self):
        first = ONDERHOUD_MACHINES[0]
        second = ONDERHOUD_MACHINES[1]
        result = build_hub_summary(
            gegevens(),
            tabellen(onderhoud_controles=[
                {"week": "2026-W49", "machine": first[2], "bewerkingsplaats": first[1],
                 "status": ROOD, "ingevuld_op": "2026-12-01T08:00:00", "storing_id": None},
                {"week": "2026-W49", "machine": first[2], "bewerkingsplaats": first[1],
                 "status": GROEN, "ingevuld_op": "2026-12-01T09:00:00", "storing_id": None},
                {"week": "2026-W48", "machine": second[2], "bewerkingsplaats": second[1],
                 "status": ROOD, "ingevuld_op": "2026-11-25T08:00:00", "storing_id": None},
            ]),
            datetime(2026, 11, 30, 12),
        )
        maintenance = result["maintenance"]
        self.assertEqual(maintenance["state"], "available")
        self.assertEqual(maintenance["week"], "2026-W49")
        self.assertEqual(maintenance["machine_count"], len(ONDERHOUD_MACHINES))
        self.assertEqual(maintenance["status_counts"]["green"], 1)
        self.assertEqual(maintenance["status_counts"]["red"], 0)
        self.assertEqual(maintenance["status_counts"]["none"], len(ONDERHOUD_MACHINES) - 1)
        self.assertEqual(maintenance["red_machines"], [])

    def test_tools_pick_best_test_and_count_this_month(self):
        result = build_hub_summary(
            gegevens(),
            tabellen(gereedschap_testen=[
                {"id": 1, "datum": "2026-11-05", "bewerking": "Draaien", "leverancier": "A",
                 "is_benchmark": True, "benchmark_id": None},
                {"id": 2, "datum": "2026-11-20", "bewerking": "Frezen", "leverancier": "B",
                 "is_benchmark": False, "benchmark_id": 1},
                {"id": 3, "datum": "2026-10-01", "bewerking": "Frezen", "leverancier": "C",
                 "is_benchmark": False, "benchmark_id": 1},
            ]),
            datetime(2026, 11, 30, 12),
        )
        tools = result["tools"]
        self.assertEqual(tools["state"], "available")
        self.assertEqual(tools["test_count"], 3)
        self.assertEqual(tools["tests_this_month"], 2)
        self.assertEqual(tools["operations_this_month"], {"Draaien": 1, "Frezen": 1})

    def test_tools_without_tests_report_empty_state(self):
        result = build_hub_summary(gegevens(), tabellen(), datetime(2026, 11, 30, 12))
        self.assertEqual(result["tools"]["state"], "empty")
        self.assertIsNone(result["tools"]["best"])

    def test_priorities_follow_app_rules_per_machine(self):
        # Verzonnen voorbeeldartikelen; huidige week 2026-49
        planning = [
            {"productienummer": "100", "plaats": "DR004", "artikel": "P.OP",
             "week": "2026-49", "uren": 2, "startVolgend": "01-12-2026"},
            {"productienummer": "101", "plaats": "DR004", "artikel": "P.ONDER",
             "week": "2026-49", "uren": 2, "startVolgend": "05-12-2026"},
            {"productienummer": "102", "plaats": "DR004", "artikel": "P.LEEG",
             "week": "2026-50", "uren": 2, "startVolgend": "08-12-2026"},
            {"productienummer": "103", "plaats": "DR004", "artikel": "P.BOVEN",
             "week": "2026-47", "uren": 3, "startVolgend": "20-11-2026"},
            {"productienummer": "104", "plaats": "DR004", "artikel": "P.LEEG",
             "week": "2026-48", "uren": 4, "startVolgend": "24-11-2026"},
            {"productienummer": "105", "plaats": "FR001", "artikel": "P.BOVEN",
             "week": "2026-49", "uren": 1, "startVolgend": "02-12-2026"},
            {"productienummer": "106", "plaats": "FR001", "artikel": "P.LEEG",
             "week": "2026-49", "uren": 1, "startVolgend": "03-12-2026"},
        ]
        stock = [
            {"artikelnummer": "P.LEEG", "voorraad": 0, "minimum": 10},
            {"artikelnummer": "P.ONDER", "voorraad": 4, "minimum": 10},
            {"artikelnummer": "P.OP", "voorraad": 10, "minimum": 10},
            {"artikelnummer": "P.BOVEN", "voorraad": 11, "minimum": 10},
        ]
        result = build_hub_summary(
            gegevens(weekbezetting=planning, voorraad=stock),
            tabellen(
                afkeur_registraties=[{
                    "productieordernr": "104", "bewerkingsplaats": "DR004", "gereed": True,
                }],
                order_prio=[
                    {"productieordernr": "105", "bewerkingsplaats": "FR001", "prio": 1},
                    {"productieordernr": "106", "bewerkingsplaats": "FR001", "prio": 0},
                ],
            ),
            datetime(2026, 12, 2, 12),
        )
        priorities = result["production"]["priorities"]
        self.assertEqual(priorities["state"], "available")
        groups = {group["name"]: group for group in priorities["groups"]}
        turning = {m["place"]: m for m in groups["A - Draaien"]["machines"]}
        dr004 = turning["DR004"]
        # Te laat (103) eerst, dan voorraad 0 (102), dan onder minimum (101); gereed (104) niet
        self.assertEqual([p["order"] for p in dr004["priorities"]], ["103", "102", "101"])
        self.assertEqual([p["rank"] for p in dr004["priorities"]], [1, 2, 3])
        self.assertEqual([p["reason"] for p in dr004["priorities"]],
                         ["late", "out_of_stock", "below_minimum"])
        self.assertEqual(dr004["priorities"][0]["start"], "20-11-2026")
        # Achterstand telt alle uren van voor deze week, ook van een gereed gemelde bewerking
        self.assertEqual(dr004["backlog"], 7)
        self.assertEqual(dr004["late_operations"], 1)
        self.assertEqual(groups["A - Draaien"]["backlog"], 7)
        capacity = {g["name"]: g for g in result["production"]["capacity"]["groups"]}
        self.assertEqual(capacity["A - Draaien"]["backlog"], groups["A - Draaien"]["backlog"])
        self.assertEqual(turning["DR003"]["priorities"], [])
        milling = {m["place"]: m for m in groups["C - Frezen"]["machines"]}
        # Vastgezet door de beheerder (105) en geen prio (106)
        self.assertEqual([(p["order"], p["reason"]) for p in milling["FR001"]["priorities"]],
                         [("105", "manual")])
        self.assertEqual([m["place"] for m in groups["C - Frezen"]["machines"]],
                         ["FR001", "FR002", "FR003", "FR005", "FR004"])

    def test_priorities_match_app_planning_prio(self):
        import pandas as pd

        from utils import prio, status

        planning = [
            {"productienummer": str(n), "plaats": plaats, "artikel": artikel,
             "week": week, "uren": 1, "startVolgend": start}
            for n, (plaats, artikel, week, start) in enumerate([
                ("VT002", "P.ONDER", "2026-49", "03-12-2026"),
                ("VT002", "P.OP", "2026-48", "01-12-2026"),
                ("VT002", "P.LEEG", "2026-50", ""),
                ("VT002", "P.LEEG", "2026-49", "02-12-2026"),
                ("VT003", "P.ONDER", "2026-49", "02-12-2026"),
            ], 200)
        ]
        stock = [
            {"artikelnummer": "P.LEEG", "voorraad": -1, "minimum": 5},
            {"artikelnummer": "P.ONDER", "voorraad": 1, "minimum": 5},
            {"artikelnummer": "P.OP", "voorraad": 5, "minimum": 5},
        ]
        manual = [{"productieordernr": "204", "bewerkingsplaats": "VT003", "prio": 2}]
        result = build_hub_summary(
            gegevens(weekbezetting=planning, voorraad=stock),
            tabellen(order_prio=manual),
            datetime(2026, 12, 2, 12),
        )
        hub = {
            (p["order"], m["place"]): p["rank"]
            for g in result["production"]["priorities"]["groups"]
            for m in g["machines"] for p in m["priorities"]
        }
        frame = pd.DataFrame(planning).assign(app_status=status.GEPLAND)
        app = prio.prio_per_bewerking(prio.rijen_per_machine(
            frame, stock, prio.handmatige_prio(manual), huidige_week="2026-49"
        ))
        self.assertEqual(hub, app)

    def test_priorities_missing_without_prio_table(self):
        tables = tabellen()
        del tables[PRIO_TABEL]
        result = build_hub_summary(gegevens(), tables, datetime(2026, 11, 30, 12))
        self.assertEqual(result["production"]["priorities"],
                         {"state": "missing", "groups": []})

    def test_invalid_source_shape_is_rejected(self):
        with self.assertRaises(ValueError):
            build_hub_summary(
                {"voorraad": {"data": {}}, "orders": None, "weekbezetting": None},
                tabellen(),
            )


if __name__ == "__main__":
    unittest.main()
