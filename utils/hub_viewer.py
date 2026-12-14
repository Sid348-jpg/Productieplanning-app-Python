"""
Alleen-lezen viewer van het Dashboard (plattegrond verspaning) voor de lokale hub.

De hub haalt de tabellen hieronder op met de login van de gebruiker zelf (Row Level Security
blijft gelden) en geeft ze aan bouw_plattegrond(). Die tekent dezelfde plattegrond en stellingen
als de app (utils/plattegrond_tekening.py, utils/stelling_tekening.py) en geeft per klikbaar
onderdeel (data-kies) alleen informatie terug: geen knoppen, geen acties, niets om op te slaan.
Per machinegroep is er ook een weergave "groep:<letter>" met alleen dat stuk van de hal. Een machine
toont zijn planning (nu bezig en wat er gepland staat, met de statusregels van utils/hub_summary.py),
een robot zijn status (staat nog niet in de planning: "unknown").
Zonder Streamlit, zodat het te testen is. Versie apart van utils/hub_summary.py.
"""

from datetime import datetime
import re

from data.bewerkingsplaatsen import GROEP_NAMEN, groepnaam_van, omschrijving_van
from data.machines import MACHINES_PER_PLAATS
from utils.hub_summary import (
    AMS, GEREED, IN_PRODUCTIE, ONDERHOUD, STORING, _active_stops, _downtime, _leeg, _order_netjes,
    _plaats_netjes, _sleutel, calculate_status_rows,
)
from utils.plattegrond_tekening import (
    ROBOTS, bovenaanzicht, groep_van_machine, groep_van_robot, groepen_op_plattegrond,
)
from utils.ruw_gietwerk import BREED_STANDAARD, schoon_breed
from utils.stelling_indeling import MACHINES, REKKEN, SOORTEN, item_titel, per_locatie, plek_info, soort_van
from utils.stelling_tekening import telling, vooraanzicht

CONTRACT_VERSION = 1
PLATTEGROND = "plattegrond"
# Tabel -> kolommen die de hub mag lezen (alleen deze, alleen lezen)
VIEWER_TABELLEN = {
    "verspaning_bundels": "id,locatie,materiaalsoort,diameter,lengte,aantal,po_nummer,artikelnummer",
    "verspaning_dragers": "id,locatie,soort,artikelnummer,po_nummer,aantal",
    "ruw_gietwerk_instelling": "id,breed",
    # planning per machine (zelfde kolommen als de hub-samenvatting)
    "order_starts": "productieordernr,bewerkingsplaats,gestart_op,gestopt_op,machine,buiten_status",
    "storingen": "id,bewerkingsplaats,soort,start_tijd,eind_tijd,status,machine",
    "order_verplaatsingen": "id,productieordernr,van_plaats,naar_plaats",
    "afkeur_registraties": "productieordernr,bewerkingsplaats,gereed",
}
# voorraad: omschrijving van een artikel; weekbezetting: de planning per machine
VIEWER_GEGEVENS = ("voorraad", "weekbezetting")
MAX_GEPLAND = 6  # zoveel geplande orders per machine in de viewer
_KIES = re.compile(r'data-kies="([^"]+)"')


def _id(rij):
    try:
        return int(rij.get("id") or 0)
    except (TypeError, ValueError):
        return 0


def _tekst(item):
    tekst = item_titel(item)
    return tekst + (f" ({item['omschrijving']})" if item.get("omschrijving") else "")


def _getal(waarde):
    try:
        getal = float(waarde)
    except (TypeError, ValueError):
        return 0.0
    return getal if getal == getal else 0.0


def _uren(waarde):
    if _leeg(waarde):
        return ""
    return f"{_getal(waarde):.1f}".replace(".", ",").removesuffix(",0") + " u"


def _order_regel(rij):
    delen = [f"order {_order_netjes(rij.get('productienummer'))}"]
    for veld in ("artikel", "omschrijving"):
        if not _leeg(rij.get(veld)):
            delen.append(str(rij[veld]).strip()[:60])
    return " · ".join(delen)


class _Planning:
    """Planning en status per machine, met dezelfde regels als de app (utils/hub_summary.py)."""

    def __init__(self, gegevens, tabellen, nu):
        self.fout = ""
        record = gegevens.get("weekbezetting")
        schema = record.get("data") if isinstance(record, dict) else None
        if not isinstance(schema, list):
            self.fout = "Planning niet beschikbaar (weekbezetting niet gelezen)."
            schema = []
        starts = tabellen.get("order_starts") or []
        storingen = tabellen.get("storingen") or []
        try:
            rijen = calculate_status_rows(
                [r for r in schema if isinstance(r, dict)], starts, storingen,
                tabellen.get("order_verplaatsingen") or [], tabellen.get("afkeur_registraties") or [], nu,
            )
        except ValueError:
            self.fout, rijen = "Planning niet beschikbaar (onjuiste gegevens).", []
        self.per_plaats = {}
        gezien = set()
        for rij in rijen:
            sleutel = _sleutel(rij.get("productienummer"), rij.get("plaats"))
            if rij["app_status"] == GEREED or sleutel in gezien:
                continue
            gezien.add(sleutel)
            self.per_plaats.setdefault(sleutel[1], []).append(rij)
        # welke machine een lopende order draait (voor DR0042/DR0043 met twee machines)
        self.draait_op = {}
        for rij in starts:
            if rij.get("buiten_status") is True or not _leeg(rij.get("gestopt_op")):
                continue
            sleutel = _sleutel(rij.get("productieordernr"), rij.get("bewerkingsplaats"))
            if not _leeg(rij.get("machine")):
                self.draait_op[sleutel] = str(rij["machine"]).strip()
        stil = _downtime(storingen, nu)
        self.storing = _active_stops(stil, nu, "Storing")
        self.onderhoud = _active_stops(stil, nu, "Onderhoud")

    def _stilstand(self, stops, plaats, naam):
        plaatsen, machines = stops
        return plaats in plaatsen or naam in machines or (plaats not in MACHINES_PER_PLAATS and plaats in machines)

    def machine(self, naam, plaats):
        """(status voor de hub, regels) van een machine op de plattegrond."""
        if not plaats:
            return None, ["Nog geen bewerkingsplaats: geen planning."]
        if self.fout:
            return None, [self.fout]
        gedeeld = plaats in MACHINES_PER_PLAATS
        rijen = sorted(self.per_plaats.get(_plaats_netjes(plaats), []),
                       key=lambda r: (str(r.get("week") or ""), _order_netjes(r.get("productienummer"))))
        bezig, gepland = [], []
        for rij in rijen:
            sleutel = _sleutel(rij.get("productienummer"), rij.get("plaats"))
            op = self.draait_op.get(sleutel)
            if rij["app_status"] in (IN_PRODUCTIE, STORING, ONDERHOUD) and sleutel in self.draait_op:
                if not gedeeld or op in (naam, plaats):
                    bezig.append(rij)
                continue
            gepland.append(rij)
        if self._stilstand(self.storing, plaats, naam):
            status = "fault"
        elif self._stilstand(self.onderhoud, plaats, naam):
            status = "maintenance"
        elif any(r["app_status"] == IN_PRODUCTIE for r in bezig):
            status = "production"
        else:
            status = "idle"
        regels = [f"Nu: {_order_regel(r)} ({r['app_status']})" for r in bezig] or ["Nu: geen order gestart."]
        if gepland:
            totaal = sum(_getal(r.get("uren")) for r in gepland)
            regels.append(f"Gepland{' (gedeeld met de andere machine)' if gedeeld else ''}: "
                          f"{len(gepland)} order{'' if len(gepland) == 1 else 's'}, {_uren(totaal)}")
            for r in gepland[:MAX_GEPLAND]:
                week = str(r.get("week") or "").strip()
                regels.append(" · ".join(x for x in (f"week {week}" if week else "", _order_regel(r), _uren(r.get("uren"))) if x))
            if len(gepland) > MAX_GEPLAND:
                regels.append(f"en nog {len(gepland) - MAX_GEPLAND} orders (zie Productieplanning)")
        else:
            regels.append("Geen orders gepland.")
        return status, regels


def _robot_info(robot_id):
    soort, bij, werkt = ROBOTS[robot_id]
    plaats = MACHINES.get(bij, ("",))[0]
    regels = [f"Bij {bij}" + (f" ({plaats})" if plaats else "")]
    if groep_van_robot(robot_id):
        regels.append(groepnaam_van(plaats))
    if werkt:
        regels.append("Status (in productie of storing) staat nog niet in de planning.")
        return {"title": f"{soort} robot", "subtitle": robot_id, "lines": regels, "status": "unknown"}
    regels.append("Nog niet in gebruik (volgend project).")
    return {"title": f"{soort} robot", "subtitle": robot_id, "lines": regels, "status": "idle"}


def _groep_info(letter, planning):
    machines = [n for n in MACHINES if groep_van_machine(n) == letter]
    statussen = [planning.machine(n, MACHINES[n][0])[0] for n in machines]
    robots = [r for r in ROBOTS if groep_van_robot(r) == letter]
    regels = [f"{len(machines)} machines en {len(robots)} robots op de plattegrond"]
    telling = [(statussen.count("production"), "in productie"), (statussen.count("fault"), "storing"),
               (statussen.count("maintenance"), "onderhoud")]
    if not planning.fout:
        regels.append(", ".join(f"{n} {t}" for n, t in telling))
    regels.append("Tik om alleen deze groep te zien.")
    return {"title": f"{letter} - {GROEP_NAMEN[letter]}", "subtitle": "Machinegroep",
            "lines": regels, "view": f"groep:{letter.lower()}"}


def _info(kies, inhoud, planning):
    """Wat de viewer toont bij een tik: titel, ondertitel, regels en eventueel een andere weergave."""
    soort, _, waarde = kies.partition(":")
    if soort == "machine" and waarde in MACHINES:
        plaats = MACHINES[waarde][0]
        regels = [groepnaam_van(plaats)] if plaats else []
        if omschrijving_van(plaats):
            regels.append(omschrijving_van(plaats))
        status, planregels = planning.machine(waarde, plaats)
        uit = {"title": waarde, "subtitle": f"Bewerkingsplaats {plaats}" if plaats else "Geen bewerkingsplaats",
               "lines": regels + planregels}
        if status:
            uit["status"] = status
        return uit
    if soort == "robot" and waarde in ROBOTS:
        return _robot_info(waarde)
    if soort == "groep" and waarde.upper() in GROEP_NAMEN:
        return _groep_info(waarde.upper(), planning)
    if soort == "rek" and waarde in REKKEN:
        return {"title": f"Stelling {waarde}", "subtitle": telling([waarde], inhoud), "lines": [],
                "view": f"rek:{waarde}"}
    if soort == "loc":
        info = plek_info(waarde) or {"code": waarde, "titel": ""}
        items = inhoud.get(info["code"]) or inhoud.get(waarde) or []
        regels = [f"{SOORTEN[soort_van(b)]}: {_tekst(b)}" for b in items] or ["Deze plek is leeg."]
        return {"title": info["code"], "subtitle": info["titel"], "lines": regels}
    return None


def bouw_plattegrond(gegevens, tabellen, ontbreekt=(), nu=None):
    """
    gegevens: {'voorraad': {'data': [...], 'bijgewerkt': ...} of None};
    tabellen: tabel uit VIEWER_TABELLEN -> rijen; ontbreekt: tabellen die niet gelezen konden worden.
    Geeft het viewer-contract: weergaven (SVG) en per data-kies de informatie.
    """
    voorraad = gegevens.get("voorraad") or {}
    omschrijvingen = {
        str(a.get("artikelnummer")): str(a.get("omschrijving") or "")
        for a in (voorraad.get("data") or []) if isinstance(a, dict) and a.get("artikelnummer")
    }
    bundels = sorted(tabellen.get("verspaning_bundels") or [], key=_id)
    dragers = sorted(tabellen.get("verspaning_dragers") or [], key=_id)
    inhoud = per_locatie(bundels, dragers, omschrijvingen)
    instelling = [r for r in tabellen.get("ruw_gietwerk_instelling") or [] if _id(r) == 1]
    breed = schoon_breed(instelling[0].get("breed")) if instelling else BREED_STANDAARD

    planning = _Planning(gegevens, tabellen, nu or datetime.now(AMS).replace(tzinfo=None))

    weergaven = [{"key": PLATTEGROND, "label": "Plattegrond", "svg": bovenaanzicht(inhoud, (), breed, hub=True)}]
    weergaven += [{"key": f"rek:{r}", "label": f"Stelling {r}", "svg": vooraanzicht(r, inhoud)} for r in REKKEN]
    weergaven += [
        {"key": f"groep:{g.lower()}", "label": f"{g} - {GROEP_NAMEN[g]}",
         "svg": bovenaanzicht(inhoud, (), breed, hub=True, groep=g)}
        for g in groepen_op_plattegrond()
    ]
    onderdelen = {}
    for weergave in weergaven:
        for kies in _KIES.findall(weergave["svg"]):
            if kies not in onderdelen and (info := _info(kies, inhoud, planning)):
                onderdelen[kies] = info
    return {
        "contract_version": CONTRACT_VERSION,
        "state": "ready",
        "title": "Plattegrond verspaning",
        "views": weergaven,
        "items": onderdelen,
        "missing": sorted(ontbreekt),
        "source_updated": voorraad.get("bijgewerkt"),
        "legend": "Blauw = materiaal, grijs = bak, bruin = pallet, gestippeld = leeg. "
                  "Tik op een zone voor alleen die machinegroep.",
    }
