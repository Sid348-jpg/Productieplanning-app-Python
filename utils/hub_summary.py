"""Versioned, read-only summaries for the local hub."""

from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import math
from zoneinfo import ZoneInfo

from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    SAMENVOEGEN,
    groepnaam_van,
    omschrijving_van,
    volgorde_van,
)
from data.machines import MACHINES_PER_PLAATS
from data.onderhoud import GROEN, ONDERHOUD_MACHINES, ORANJE, ROOD
from utils import gereedschap_berekening as bk
from utils.onderhoud import laatste_controle, machine_kleur, week_code
from utils import prio_regels
from utils.werktijd import rooster_minuten


CONTRACT_VERSION = 3
AMS = ZoneInfo("Europe/Amsterdam")
IN_PRODUCTIE = "🟢 In productie"
GESTOPT = "🟠 Gestopt"
STORING = "🔴 Storing"
ONDERHOUD = "🔧 Onderhoud"
GEPLAND = "🟣 Gepland"
GEREED = "🔵 Order Gereed"
STATUS_VOLGORDE = (IN_PRODUCTIE, GESTOPT, STORING, ONDERHOUD, GEPLAND, GEREED)
PLAATS_OMZETTEN = SAMENVOEGEN
GEGEVENS_NAMEN = ("voorraad", "orders", "weekbezetting")
STATUS_TABELLEN = (
    "order_starts",
    "storingen",
    "order_verplaatsingen",
    "afkeur_registraties",
)
ONDERHOUD_TABELLEN = ("onderhoud_controles", "gereedschap_testen")
PRIO_TABEL = "order_prio"
PRIO_REDENEN = {
    "vast": "manual",
    prio_regels.TE_LAAT: "late",
    1: "out_of_stock",
    2: "below_minimum",
    3: "at_minimum",
}


def _leeg(value):
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    try:
        return bool(value != value)
    except (TypeError, ValueError):
        return False


def _order_netjes(value):
    if _leeg(value):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.split("/", 1)[0].strip()


def _plaats_netjes(value):
    if _leeg(value):
        return ""
    text = str(value).strip().upper()
    return PLAATS_OMZETTEN.get(text, text)


def _sleutel(order, plaats):
    return _order_netjes(order), _plaats_netjes(plaats)


def _machines_van(plaats):
    return MACHINES_PER_PLAATS.get(plaats, (plaats,))


def _parse_utc(value):
    if _leeg(value):
        return None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(AMS).replace(tzinfo=None)


def _week_grenzen(value):
    text = str(value)
    parts = text.strip().replace("-", " ").split()
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        return None
    try:
        monday = date.fromisocalendar(int(parts[0]), int(parts[1]), 1)
    except ValueError:
        return None
    begin = datetime.combine(monday, time.min)
    return begin, begin + timedelta(days=7)


def _downtime(records, now):
    current_monday = now.date() - timedelta(days=now.weekday())
    end_of_week = datetime.combine(current_monday + timedelta(days=7), time.min)
    result = []
    for row in records:
        place = _plaats_netjes(row.get("bewerkingsplaats"))
        start = _parse_utc(row.get("start_tijd"))
        if not place or start is None:
            continue
        end = _parse_utc(row.get("eind_tijd"))
        if end is None:
            end = max(end_of_week, start + timedelta(minutes=1))
        if end <= start:
            continue
        all_machines = _machines_van(place)
        machine = str(row.get("machine") or "").strip()
        machines = (
            (machine,)
            if machine and machine not in ("Beide", place) and machine in all_machines
            else all_machines
        )
        result.append(
            {
                "place": place,
                "machines": machines,
                "whole_place": len(machines) == len(all_machines),
                "kind": str(row.get("soort") or ""),
                "status": str(row.get("status") or ""),
                "start": start,
                "end": end,
            }
        )
    return result


def _active_stops(records, now, kind):
    machines = set()
    machines_by_place = {}
    for row in records:
        if row["kind"] != kind or row["status"] == "Opgelost":
            continue
        if row["start"] <= now < row["end"]:
            machines.update(row["machines"])
            machines_by_place.setdefault(row["place"], set()).update(row["machines"])
    places = {
        place
        for place, stopped in machines_by_place.items()
        if set(_machines_van(place)) <= stopped
    }
    return places, machines


def _maintenance_in_week(records, place, week, now):
    bounds = _week_grenzen(week)
    if bounds is None:
        return False
    begin, end = bounds
    begin = max(begin, now)
    return any(
        row["kind"] == "Onderhoud"
        and row["place"] == place
        and row["whole_place"]
        and row["status"] != "Opgelost"
        and row["start"] < end
        and row["end"] > begin
        for row in records
    )


def _movement_map(records):
    def sort_key(row):
        value = row.get("id")
        try:
            return 0, int(value)
        except (TypeError, ValueError):
            return 1, str(value or "")

    result = {}
    for row in sorted(records, key=sort_key):
        order, old_place = _sleutel(
            row.get("productieordernr"), row.get("van_plaats")
        )
        new_place = _plaats_netjes(row.get("naar_plaats"))
        if order and old_place and new_place and new_place != old_place:
            result[(order, old_place)] = new_place
    return result


def _moved_place(order, place, movements):
    key = _sleutel(order, place)
    seen = set()
    while key in movements and key not in seen:
        seen.add(key)
        key = key[0], movements[key]
    return key[1] if seen else place


def calculate_status_rows(
    planning, starts, downtime_rows, movements, completed, now=None
):
    """Apply the app's production status rules to uncached source rows."""
    now = now or datetime.now(AMS).replace(tzinfo=None)
    if not planning:
        return []
    required = {"productienummer", "plaats"}
    if any(not required <= row.keys() for row in planning):
        raise ValueError("Invalid production planning data.")

    movement_map = _movement_map(movements)
    rows = []
    for row in planning:
        item = dict(row)
        item["plaats"] = _moved_place(
            item.get("productienummer"), item.get("plaats"), movement_map
        )
        rows.append(item)

    downtime = _downtime(downtime_rows, now)
    breakdown_places, breakdown_machines = _active_stops(downtime, now, "Storing")
    maintenance_places, maintenance_machines = _active_stops(
        downtime, now, "Onderhoud"
    )
    has_gereed_column = any("gereed" in row for row in completed)
    completed_keys = set()
    for row in completed:
        if not has_gereed_column or row.get("gereed") is True:
            completed_keys.add(
                _sleutel(row.get("productieordernr"), row.get("bewerkingsplaats"))
            )

    starts_sorted = sorted(
        (row for row in starts if row.get("buiten_status") is not True),
        key=lambda row: _parse_utc(row.get("gestart_op")) or datetime.min,
    )
    last_start = {}
    for row in starts_sorted:
        key = _sleutel(row.get("productieordernr"), row.get("bewerkingsplaats"))
        if not key[0] or not key[1]:
            continue
        machine = row.get("machine")
        if _leeg(machine):
            machine = _plaats_netjes(row.get("bewerkingsplaats"))
        else:
            machine = str(machine).strip()
        last_start[key] = row.get("gestopt_op"), machine

    current_week = f"{now.isocalendar().year}-{now.isocalendar().week:02d}"
    first_week = {}
    row_keys = []
    for row in rows:
        key = _sleutel(row.get("productienummer"), row.get("plaats"))
        row_keys.append(key)
        week = str(row.get("week") or current_week)
        if key not in first_week or week < first_week[key]:
            first_week[key] = week

    status_by_key = {}
    for key, row in zip(row_keys, rows):
        if key in status_by_key:
            continue
        place = _plaats_netjes(row.get("plaats"))
        if key in completed_keys:
            status_by_key[key] = GEREED
            continue
        if key in last_start:
            stopped_at, machine = last_start[key]
            if _leeg(stopped_at):
                if _plaats_netjes(machine) in breakdown_places or machine in breakdown_machines:
                    status_by_key[key] = STORING
                elif _plaats_netjes(machine) in maintenance_places or machine in maintenance_machines:
                    status_by_key[key] = ONDERHOUD
                else:
                    status_by_key[key] = IN_PRODUCTIE
            elif place in breakdown_places:
                status_by_key[key] = STORING
            elif place in maintenance_places:
                status_by_key[key] = ONDERHOUD
            else:
                status_by_key[key] = GESTOPT
            continue
        if place in breakdown_places:
            status_by_key[key] = STORING
        elif place in maintenance_places:
            status_by_key[key] = ONDERHOUD
        else:
            week = max(first_week[key], current_week)
            status_by_key[key] = (
                ONDERHOUD
                if _maintenance_in_week(downtime, place, week, now)
                else GEPLAND
            )

    return [
        {**row, "app_status": status_by_key[key]}
        for key, row in zip(row_keys, rows)
    ]


def _number(value):
    if value is None or isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace("€", "").replace(" ", "").strip()
    if not text:
        return 0.0
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return 0.0


def beschikbaar_deel_periode(place, begin, end, downtime):
    """Share the app's working-time and overlapping-downtime calculation."""
    place = _plaats_netjes(place)
    if not any(row["place"] == place for row in downtime):
        return 1.0
    total = rooster_minuten(begin, end)
    if total <= 0:
        return 1.0
    machines = _machines_van(place)
    stopped = 0.0
    for machine in machines:
        periods = sorted(
            (max(row["start"], begin), min(row["end"], end))
            for row in downtime
            if row["place"] == place
            and machine in row["machines"]
            and row["start"] < end
            and row["end"] > begin
        )
        merged = []
        for start, finish in periods:
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], finish))
            else:
                merged.append((start, finish))
        stopped += sum(rooster_minuten(start, finish) for start, finish in merged)
    return min(1.0, max(0.0, 1 - stopped / (total * len(machines))))


def _app_number(value):
    try:
        hours = float(value)
    except (TypeError, ValueError):
        return 0.0
    return hours if math.isfinite(hours) else 0.0


def _stock_article(row):
    stock = _app_number(row.get("voorraad"))
    reservations = _app_number(row.get("reserveringen"))
    available = stock - reservations
    if not math.isfinite(available):
        raise ValueError("Invalid stock availability.")
    number = row.get("artikelnummer")
    description = row.get("omschrijving")
    return {
        "number": "" if number is None else str(number),
        "description": "" if description is None else str(description),
        "stock": stock,
        "reservations": reservations,
        "available": available,
        "minimum": _app_number(row.get("minimum")),
    }


def calculate_capacity_rows(planning, downtime_rows, now):
    monday = now.date() - timedelta(days=now.weekday())
    starts = [datetime.combine(monday + timedelta(weeks=i), time.min) for i in range(7)]
    weeks = [f"{start.isocalendar().year}-{start.isocalendar().week:02d}" for start in starts]
    capacity = Counter()
    places = {}
    for item in BEWERKINGSPLAATSEN:
        group = groepnaam_van(item["plaats"])
        amount = 0 if item.get("reserve") else item["week_capa"]
        capacity[group] += amount
        if amount:
            places.setdefault(group, []).append((item["plaats"], amount))

    hours = Counter()
    groups = {name for name, amount in capacity.items() if amount > 0}
    for row in planning:
        week = str(row.get("week", ""))
        if week > weeks[-1]:
            continue
        bucket = "backlog" if week < weeks[0] else week
        if bucket != "backlog" and bucket not in weeks:
            continue
        group = groepnaam_van(row.get("plaats"))
        groups.add(group)
        hours[group, bucket] += _app_number(row.get("uren"))

    downtime = _downtime(downtime_rows, now)
    return {
        "weeks": weeks,
        "groups": [
            {
                "name": group,
                "capacity": capacity[group],
                "backlog": hours[group, "backlog"],
                "weeks": [
                    {
                        "hours": hours[group, week],
                        "available": sum(
                            amount * beschikbaar_deel_periode(
                                place, start, start + timedelta(days=7), downtime
                            )
                            for place, amount in places.get(group, ())
                        ),
                    }
                    for week, start in zip(weeks, starts)
                ],
            }
            for group in sorted(groups)
        ],
    }


def _start_datum(value):
    try:
        return datetime.strptime(str(value or "").strip(), "%d-%m-%Y")
    except ValueError:
        return datetime.max


def calculate_priority_rows(planning, stock, prio_rows, now):
    """Backlog and Prio 1-3 per machine, using the app's priority rules."""
    current_week = f"{now.isocalendar().year}-{now.isocalendar().week:02d}"
    backlog = Counter()
    late_open = Counter()
    operations = {}
    late = set()
    for row in planning:
        week = str(row.get("week") or "")
        hours = _app_number(row.get("uren"))
        is_late = bool(week) and week < current_week
        place = _plaats_netjes(row.get("plaats"))
        if is_late and place:
            backlog[place] += hours
        key = _sleutel(row.get("productienummer"), row.get("plaats"))
        if not key[0] or not key[1] or row.get("app_status") == GEREED:
            continue
        if is_late and hours > 0:
            late.add(key)
        start = _start_datum(row.get("startVolgend"))
        if key not in operations or start < operations[key]["start"]:
            operations[key] = {
                "article": str(row.get("artikel") or "").strip(),
                "description": str(row.get("omschrijving") or "").strip(),
                "start": start,
                "start_text": str(row.get("startVolgend") or "").strip(),
                "status": row.get("app_status") or "",
            }
    for key in late:
        late_open[key[1]] += 1

    voorraad = prio_regels.voorraad_per_artikel(stock)
    handmatig = prio_regels.handmatige_prio(prio_rows, _sleutel)
    bewerkingen = {
        key: (item["article"], item["start"], key in late)
        for key, item in operations.items()
    }
    rijen = prio_regels.rijen_uit_bewerkingen(bewerkingen, voorraad, handmatig)

    places = {
        _plaats_netjes(item["plaats"])
        for item in BEWERKINGSPLAATSEN
        if groepnaam_van(item["plaats"]) != "Zonder groep"
    }
    places |= {
        place for place in set(backlog) | set(rijen)
        if groepnaam_van(place) != "Zonder groep"
    }
    groups = {}
    for place in sorted(places, key=volgorde_van):
        items = []
        for rank, key in enumerate(rijen.get(place, [])[:prio_regels.PLEKKEN], start=1):
            item = operations[key]
            reason = prio_regels.reden(key, bewerkingen, voorraad, handmatig)
            items.append({
                "rank": rank,
                "order": key[0],
                "article": item["article"],
                "description": item["description"],
                "start": item["start_text"],
                "status": item["status"],
                "reason": PRIO_REDENEN[reason],
            })
        groups.setdefault(groepnaam_van(place), []).append({
            "place": place,
            "name": omschrijving_van(place),
            "backlog": backlog[place],
            "late_operations": late_open[place],
            "priorities": items,
        })
    return {
        "state": "available",
        "groups": [
            {
                "name": name,
                "backlog": sum(machine["backlog"] for machine in machines),
                "machines": machines,
            }
            for name, machines in sorted(groups.items())
        ],
    }


def _maintenance_summary(controles, storingen, now):
    """Weekly maintenance colours per machine, using the app's own rules."""
    week = week_code(now.date())
    storingen_per_id = {
        str(row.get("id")): row for row in storingen if row.get("id") is not None
    }
    this_week = [row for row in controles if str(row.get("week") or "") == week]
    counts = Counter()
    red_machines = []
    for _, place, machine, _ in ONDERHOUD_MACHINES:
        kleur = machine_kleur(laatste_controle(this_week, machine), storingen_per_id)
        counts[kleur or "geen"] += 1
        if kleur == ROOD:
            red_machines.append({"machine": machine, "bewerkingsplaats": place})
    open_stops = Counter(
        str(row.get("soort") or "") for row in storingen if row.get("status") != "Opgelost"
    )
    return {
        "state": "available",
        "week": week,
        "machine_count": len(ONDERHOUD_MACHINES),
        "status_counts": {
            "green": counts[GROEN],
            "orange": counts[ORANJE],
            "red": counts[ROOD],
            "none": counts["geen"],
        },
        "red_machines": red_machines,
        "open_breakdown_count": open_stops.get("Storing", 0),
        "open_maintenance_count": open_stops.get("Onderhoud", 0),
    }


def _benchmark_van(tests, test):
    bm_id = test.get("benchmark_id")
    if bm_id is None:
        return None
    for row in tests:
        if str(row.get("id")) == str(bm_id):
            return row
    return None


def _tools_summary(tests, now):
    """Tool-test figures, matching the planning app's dashboard tile."""
    maand = now.strftime("%Y-%m")
    this_month = [row for row in tests if str(row.get("datum") or "")[:7] == maand]
    best, best_pct = None, None
    for row in tests:
        benchmark = _benchmark_van(tests, row)
        pct = bk.score(row, benchmark)["Kosten/stuk"] if benchmark else None
        if pct is not None and round(pct) < 0 and (best_pct is None or pct < best_pct):
            best, best_pct = row, pct
    return {
        "state": "empty" if not tests else "available",
        "test_count": len(tests),
        "tests_this_month": len(this_month),
        "operations_this_month": dict(
            Counter(str(row.get("bewerking") or "-") for row in this_month)
        ),
        "best": None
        if best is None
        else {
            "operation": str(best.get("bewerking") or "-"),
            "supplier": str(best.get("leverancier") or "-"),
            "cost_per_piece_change_pct": round(best_pct),
        },
    }


def build_hub_summary(gegevens, tables, now=None):
    """Build the minimal hub summary from data already authorized by the user."""
    now = now or datetime.now(AMS).replace(tzinfo=None)
    generated_at = datetime.now(timezone.utc).isoformat()
    sources = {}
    data = {}
    missing = []
    for name in GEGEVENS_NAMEN:
        record = gegevens.get(name)
        if record is None:
            sources[name] = {"state": "missing", "updated_at": None}
            missing.append(name)
            continue
        if not isinstance(record, dict):
            raise ValueError(f"Invalid {name} source record.")
        value = record.get("data")
        if not isinstance(value, list):
            raise ValueError(f"Invalid {name} source data.")
        if any(not isinstance(row, dict) for row in value):
            raise ValueError(f"Invalid {name} source rows.")
        data[name] = value
        sources[name] = {
            "state": "empty" if not value else "available",
            "updated_at": record.get("bijgewerkt"),
        }

    if missing:
        return {
            "contract_version": CONTRACT_VERSION,
            "state": "missing",
            "missing_sources": missing,
            "generated_at": generated_at,
            "sources": sources,
        }
    if any(
        not isinstance(tables.get(name), list)
        or any(not isinstance(row, dict) for row in tables[name])
        for name in STATUS_TABELLEN + ONDERHOUD_TABELLEN
    ):
        raise ValueError("Invalid Production Planning status data.")

    stock = data["voorraad"]
    schedule = data["weekbezetting"]
    hours_by_week = Counter()
    for row in schedule:
        week = str(row.get("week") or "")
        if week:
            hours_by_week[week] += _number(row.get("uren"))

    status_rows = calculate_status_rows(
        schedule,
        tables["order_starts"],
        tables["storingen"],
        tables["order_verplaatsingen"],
        tables["afkeur_registraties"],
        now,
    )
    status_counts = Counter(row["app_status"] for row in status_rows)
    return {
        "contract_version": CONTRACT_VERSION,
        "state": "ready",
        "generated_at": generated_at,
        "sources": sources,
        "stock": {
            "state": "empty" if not stock else "available",
            "article_count": len(stock),
            "articles": [_stock_article(article) for article in stock],
            "below_minimum_count": sum(
                1
                for article in stock
                if _number(article.get("minimum")) > 0
                and _number(article.get("voorraad")) < _number(article.get("minimum"))
            ),
        },
        "orders": {
            "state": "empty" if not data["orders"] else "available",
            "open_order_count": len(data["orders"]),
        },
        "production": {
            "state": "empty" if not schedule else "available",
            "operation_count": len(schedule),
            "status_counts": {
                status: status_counts.get(status, 0) for status in STATUS_VOLGORDE
            },
            "hours_by_week": dict(sorted(hours_by_week.items())),
            "capacity": calculate_capacity_rows(status_rows, tables["storingen"], now),
            "priorities": (
                calculate_priority_rows(status_rows, stock, tables[PRIO_TABEL], now)
                if isinstance(tables.get(PRIO_TABEL), list)
                and all(isinstance(row, dict) for row in tables[PRIO_TABEL])
                else {"state": "missing", "groups": []}
            ),
        },
        "maintenance": _maintenance_summary(
            tables["onderhoud_controles"], tables["storingen"], now
        ),
        "tools": _tools_summary(tables["gereedschap_testen"], now),
    }
