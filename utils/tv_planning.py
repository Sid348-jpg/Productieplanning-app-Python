# Gegevens voor de TV-weergave (paginas/tv.py): de planning van één machine en wie een order
# gestart en gestopt heeft. Zelfde berekening als de Productieplanning (paginas/planning.py),
# alleen lezen.
import datetime as dt

import pandas as pd

from data.bewerkingsplaatsen import juiste_plaats, omschrijving_van
from utils.opslag import laad_gegevens
from utils.planning_kaarten import order_tegel
from utils.prio import laad_handmatige_prio, prio_per_bewerking, prio_tekst, rijen_per_machine
from utils.status import (
    AMS, GEPLAND, _haal_tabel, _order_netjes, _sleutel, status_per_bewerking,
)
from utils.week_schuiven import achterstand_zonder_gereed, schuif_uren

AANTAL_WEKEN_VOORUIT = 6


def _week_code(datum):
    jaar, week, _ = datum.isocalendar()
    return f"{jaar}-{week:02d}"


def planning_van_machine(plaats):
    """
    De bewerkingen van een bewerkingsplaats als lijst met
    {"order", "artikel", "tegel" (HTML)}, op startdatum volgende bewerking.
    """
    planning = status_per_bewerking()
    if planning.empty:
        return []
    planning["plaats"] = planning["plaats"].map(juiste_plaats)
    voorraad, _ = laad_gegevens("voorraad")
    prio_van = prio_per_bewerking(rijen_per_machine(planning, voorraad, laad_handmatige_prio()))
    planning["uren"] = pd.to_numeric(planning["uren"], errors="coerce").fillna(0)
    planning["start_volgend"] = pd.to_datetime(planning["startVolgend"], format="%d-%m-%Y", errors="coerce")

    vandaag = dt.date.today()
    huidige = _week_code(vandaag)
    planning = achterstand_zonder_gereed(planning, huidige)
    planning, geschoven = schuif_uren(planning, huidige)
    komende = [_week_code(vandaag + dt.timedelta(weeks=i)) for i in range(AANTAL_WEKEN_VOORUIT + 1)]

    def label(code):
        return f"Wk {int(code[-2:])}"

    def kolom(code):
        code = str(code)
        if code < huidige:
            return "Achterstand"
        return "Later" if code > komende[-1] else label(code)

    planning = planning[planning["plaats"] == juiste_plaats(plaats)]
    if planning.empty:
        return []
    weken = [label(c) for c in komende] + ["Later"]
    uit = []
    groepen = planning.groupby(["productienummer", "artikel"], dropna=False, sort=False)
    for (nr, artikel), regels in sorted(
        groepen, key=lambda g: (g[1]["start_volgend"].min() if g[1]["start_volgend"].notna().any()
                                else pd.Timestamp.max)
    ):
        eerste = regels.iloc[0]
        uren = regels.groupby(regels["week"].map(kolom))["uren"].sum()
        status = eerste["app_status"] if eerste["app_status"] != GEPLAND else ""
        schuif = geschoven.get((eerste["plaats"], str(nr), str(artikel)), {})
        start = regels["start_volgend"].min()
        tegel = order_tegel(
            {
                "artikel": str(artikel),
                "productienr": str(nr),
                "omschrijving": eerste.get("omschrijving") or "",
                "status": status,
                "status_tekst": eerste.get("app_status_tekst") if status else "",
                "prio": prio_tekst(prio_van.get(_sleutel(nr, eerste["plaats"]))),
                "start": "" if pd.isna(start) else start.strftime("%d-%m-%Y"),
                "achterstand": uren.get("Achterstand", 0),
                "naar_voren": [(label(w), u) for w, u in sorted(schuif.get("naar_voren", {}).items())],
                "te_laat": schuif.get("te_laat", 0),
            },
            [(w, uren.get(w, 0)) for w in weken],
            label(huidige),
        )
        uit.append({"order": _order_netjes(nr), "artikel": str(artikel), "tegel": tegel})
    return uit


def _tijd(waarde):
    if waarde is None or pd.isna(waarde) or not str(waarde).strip():
        return ""
    try:
        return pd.to_datetime(waarde, utc=True).tz_convert(AMS).strftime("%d-%m-%Y %H:%M")
    except (ValueError, TypeError):
        return ""


def starts_van_order(order):
    """Alle starts van een productieorder (alle bewerkingen), nieuwste eerst, als tekstvelden."""
    starts = _haal_tabel("order_starts")
    if starts.empty or "productieordernr" not in starts.columns:
        return []
    regels = [r for r in starts.to_dict("records") if _order_netjes(r.get("productieordernr")) == _order_netjes(order)]
    regels.sort(key=lambda r: str(r.get("gestart_op") or ""), reverse=True)
    uit = []
    for r in regels:
        plaats = str(r.get("bewerkingsplaats") or "")
        machine = r.get("machine")
        operator = r.get("operator")
        gemaakt = r.get("aantal_gemaakt")
        uit.append({
            "machine": str(machine) if isinstance(machine, str) and machine != plaats else (omschrijving_van(plaats) or plaats),
            "operator": str(operator) if isinstance(operator, str) and operator else "onbekend",
            "gestart": _tijd(r.get("gestart_op")),
            "gestopt": _tijd(r.get("gestopt_op")),
            "gemaakt": None if gemaakt is None or pd.isna(gemaakt) else int(gemaakt),
        })
    return uit
