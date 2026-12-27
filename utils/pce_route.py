# PCE per route (Dashboard): de orders ingedeeld in vaste routes, met per stap de score
# en tussen de stappen de gemiddelde wachttijd.
# De rekenregels zijn dezelfde als op de PCE-pagina (utils/pce.py):
#   PCE van een stap  = bewerkingstijd / (wachttijd vóór de stap + tijd op de machine)
#   PCE van een route = bewerkingstijd / doorlooptijd van de hele order
import datetime as dt

from data.bewerkingsplaatsen import GROEP_NAMEN, groep_van, juiste_plaats
from utils.pce import basis_nummer, lokale_tijd, tussen_minuten
from utils.plek_orders import GEREED_PRODUCT, PARK_VERTANDEN, PARK_WASSEN, plek_status
# Staat nu in utils/pce.py (samen met de inproductiedatums één keer opgehaald);
# hier ook te importeren, zoals voorheen.
from utils.pce import productie_gereed_datums  # noqa: F401

# Stappen zonder machine
INVOER = "Invoer order"
MATERIAAL = "Wachten op materiaal"  # inkoop besteld -> materiaal klaar (levertijd)
INBOEKEN = "Inboeken"

# Machinestappen
DRAAIEN = "Draaien"
EMAG_EISELE = "Emag / Eisele"
VERTANDEN = "Vertanden"
BROOTSEN = "Brootsen"
FREZEN = "Frezen"
WASSEN = "Wassen"
AFPERSEN = "Afpersen"

# Parkeerplaatsen (Dashboard: bakken en pallets met een PO-nummer); de duur is hoe lang de order
# er stond (van plaatsen tot weghalen), dezelfde namen als de plekstatus in de planning.
PARKEERSTAPPEN = {PARK_VERTANDEN, PARK_WASSEN, GEREED_PRODUCT}

# De routes: nummer, naam en de stappen op volgorde.
ROUTES = [
    {"nr": 1, "naam": "Draaien + vertanden",
     "stappen": [INVOER, MATERIAAL, DRAAIEN, PARK_VERTANDEN, VERTANDEN, PARK_WASSEN, WASSEN,
                 GEREED_PRODUCT, INBOEKEN]},
    {"nr": 2, "naam": "Draaien + brootsen",
     "stappen": [INVOER, MATERIAAL, DRAAIEN, BROOTSEN, PARK_WASSEN, WASSEN, GEREED_PRODUCT, INBOEKEN]},
    {"nr": 3, "naam": "Draaien",
     "stappen": [INVOER, MATERIAAL, DRAAIEN, PARK_WASSEN, WASSEN, GEREED_PRODUCT, INBOEKEN]},
    {"nr": 4, "naam": "Frezen",
     "stappen": [INVOER, FREZEN, PARK_WASSEN, WASSEN, GEREED_PRODUCT, INBOEKEN]},
    {"nr": 5, "naam": "Frezen + afpersen",
     "stappen": [INVOER, FREZEN, AFPERSEN, INBOEKEN]},
    {"nr": 6, "naam": "Emag / Eisele",
     "stappen": [INVOER, MATERIAAL, EMAG_EISELE, PARK_WASSEN, WASSEN, GEREED_PRODUCT, INBOEKEN]},
]
MACHINESTAPPEN = {DRAAIEN, EMAG_EISELE, VERTANDEN, BROOTSEN, FREZEN, WASSEN, AFPERSEN}


def stap_van(plaats):
    """Bewerkingsplaats -> naam van de stap, of None als de plaats in geen route voorkomt."""
    plaats = juiste_plaats(plaats or "").upper()
    if plaats.startswith("WAS"):
        return WASSEN
    if plaats == "AFPERS":
        return AFPERSEN
    if plaats.startswith("BR"):
        return BROOTSEN
    if plaats.startswith("VT"):
        return VERTANDEN
    groep = groep_van(plaats)
    if groep == "C" or plaats.startswith("FR"):
        return FREZEN
    if groep == "B":
        return EMAG_EISELE
    if groep == "A" or plaats.startswith("DR"):
        return DRAAIEN
    return None


def route_van(stappen):
    """Welke route een order volgt, herkend aan de machinestappen. None = geen route."""
    stappen = set(stappen)
    if EMAG_EISELE in stappen:
        return 6
    if VERTANDEN in stappen:
        return 1
    if BROOTSEN in stappen:
        return 2
    if FREZEN in stappen and AFPERSEN in stappen:
        return 5
    if FREZEN in stappen:
        return 4
    if DRAAIEN in stappen:
        return 3
    return None


# Bewerkingsplaatsen die nooit in de app worden ingevuld en dus niet meetellen
NIET_IN_APP = {"CONT01"}


def geplande_plaatsen(routes_lijst):
    """
    Bewaarde Bemet-routes (gegevens 'routes', zie utils/overgeslagen.py) ->
    {productieorder: set van bewerkingsplaatsen die in de app ingevuld moeten worden}.
    Alleen groep A t/m F: plaatsen zonder groep (bijv. Assemblage, Lakken) kun je in de
    app niet starten. CONT01 (Controle) telt niet mee.
    """
    uitkomst = {}
    for r in routes_lijst or []:
        nr = str(r.get("po") or "").strip()
        plaatsen = {
            juiste_plaats(o.get("plaats") or "")
            for o in r.get("ops") or []
        }
        plaatsen = {p for p in plaatsen if p and p not in NIET_IN_APP and groep_van(p) in GROEP_NAMEN}
        if nr and plaatsen:
            uitkomst[nr] = plaatsen
    return uitkomst


def is_compleet(po, gepland, gereed_datums):
    """
    True als de order helemaal is ingevuld:
    - elke bewerking die Bemet voor de order plande is gestart, gestopt en gereedgemeld met
      insteltijd en cyclustijd (dan staat ze in po['ops']), en
    - de order is in Bemet productie gereed gemeld (stap Inboeken).
    Staat de order niet in de bewaarde Bemet-routes, dan moeten alle machinestappen van de
    herkende route er zijn.
    """
    if not (
        gereed_datums.get(po["nr"])
        or gereed_datums.get(basis_nummer(po["nr"]))
        or any(gereed_datums.get(n) for n in po.get("nummers", []))
    ):
        return False
    ingevuld = {juiste_plaats(o["plaats"]) for o in po["ops"]}
    plaatsen = set()
    for n in [po["nr"]] + list(po.get("nummers", [])):
        plaatsen |= gepland.get(n, set())
    if plaatsen:
        return plaatsen <= ingevuld
    stappen = {stap_van(p) for p in ingevuld} - {None}
    nr = route_van(stappen)
    if nr is None:
        return False
    route = next(r for r in ROUTES if r["nr"] == nr)
    return all(naam in stappen for naam in route["stappen"] if naam in MACHINESTAPPEN)


def splits_compleet(orders, gepland, gereed_datums):
    """Orders -> (complete orders, aantal niet complete orders die wel in een route passen)."""
    compleet, niet_compleet = [], 0
    for po in orders:
        if is_compleet(po, gepland, gereed_datums):
            compleet.append(po)
        elif route_van({stap_van(o["plaats"]) for o in po["ops"]} - {None}) is not None:
            niet_compleet += 1
    return compleet, niet_compleet


def _nieuwe_stap():
    return {
        "bewerking": 0.0, "door": 0.0,  # voor de PCE van de stap
        "wacht_voor": 0.0,  # opgeteld over de orders met deze stap
        "duur": 0.0,  # stappen zonder machine: opgetelde duur
        "aantal": 0,  # orders met deze stap (met een tijd)
    }


def plek_duren(historie, vrije_dagen=()):
    """
    Plaatsingen (stelling_opslag.historie(): ook weggehaalde) -> {order: {parkeerstap: minuten}}.
    De order is het nummer vóór de "/", net als in bereken_pce (12345/010 en 12345/020 = 12345).
    Alleen weggehaalde plaatsingen tellen. Stond een order met meer bakken op hetzelfde soort plek,
    dan telt van de eerste keer plaatsen tot de laatste keer weghalen (roostertijd, net als de PCE).
    """
    tijden = {}
    for r in historie or []:
        po = basis_nummer(r.get("po_nummer"))
        stap = plek_status(r.get("locatie"))
        if not po or stap not in PARKEERSTAPPEN or not r.get("weggehaald_op"):
            continue
        try:
            van, tot = lokale_tijd(r.get("bijgewerkt")), lokale_tijd(r.get("weggehaald_op"))
        except (TypeError, ValueError):
            continue
        if van is None or tot is None:
            continue
        oud = tijden.setdefault(po, {}).get(stap)
        tijden[po][stap] = (min(van, oud[0]), max(tot, oud[1])) if oud else (van, tot)
    return {
        po: {stap: tussen_minuten(van, tot, vrije_dagen) for stap, (van, tot) in per_stap.items()}
        for po, per_stap in tijden.items()
    }


def bereken_routes(orders, gereed_datums, vrije_dagen=(), duren_op_plek=None):
    """
    orders: de orders uit bereken_pce (alleen die in de gekozen periode).
    duren_op_plek: uitkomst van plek_duren (hoe lang een order op een parkeerplaats stond).
    Geeft per route: aantal orders, PCE van de route en per stap de cijfers.
    """
    duren_op_plek = duren_op_plek or {}
    uitkomst = {}
    for route in ROUTES:
        uitkomst[route["nr"]] = {
            "route": route,
            "orders": 0,
            "bewerking": 0.0,
            "doorlooptijd": 0.0,
            "stappen": {naam: _nieuwe_stap() for naam in route["stappen"]},
        }

    for po in orders:
        per_stap = {}
        for o in po["ops"]:
            naam = stap_van(o["plaats"])
            if naam:
                per_stap.setdefault(naam, []).append(o)
        nr = route_van(per_stap)
        if nr is None:
            continue
        r = uitkomst[nr]
        r["orders"] += 1
        r["bewerking"] += po["bewerking"]
        r["doorlooptijd"] += po["doorlooptijd"]

        for naam, s in r["stappen"].items():
            if naam in MACHINESTAPPEN:
                ops = per_stap.get(naam)
                if not ops:
                    continue
                s["aantal"] += 1
                s["bewerking"] += sum(o["bewerking"] for o in ops)
                s["door"] += sum(o["wacht"] + o["op_machine"] for o in ops)
                s["wacht_voor"] += sum(o.get("wacht_voor", 0.0) for o in ops)
            elif naam == INVOER:
                s["aantal"] += 1
                s["duur"] += po.get("vooraf1", 0.0)
            elif naam == MATERIAAL:
                s["aantal"] += 1
                s["duur"] += po.get("vooraf2", 0.0)
            elif naam in PARKEERSTAPPEN:
                op_plek = duren_op_plek.get(basis_nummer(po["nr"])) or {}
                if naam in op_plek:
                    s["aantal"] += 1
                    s["duur"] += op_plek[naam]
            elif naam == INBOEKEN:
                gereed = (
                    gereed_datums.get(po["nr"])
                    or gereed_datums.get(basis_nummer(po["nr"]))
                    or max((gereed_datums[n] for n in po.get("nummers", []) if gereed_datums.get(n)), default=None)
                )
                if gereed:
                    s["aantal"] += 1
                    s["duur"] += tussen_minuten(po["laatste_stop"], gereed, vrije_dagen)

    for r in uitkomst.values():
        r["pce"] = r["bewerking"] / r["doorlooptijd"] * 100 if r["doorlooptijd"] > 0 else None
        for naam, s in r["stappen"].items():
            s["pce"] = s["bewerking"] / s["door"] * 100 if s["door"] > 0 else None
            s["gem_wacht_voor"] = s["wacht_voor"] / s["aantal"] if s["aantal"] else None
            s["gem_duur"] = s["duur"] / s["aantal"] if s["aantal"] else None
            # Hoeveel orders van deze route deze stap missen (bijv. wassen niet gestart/gestopt)
            s["ontbreekt"] = r["orders"] - s["aantal"]
    return uitkomst


def totaal_pce(routes):
    """PCE van alle orders in de routes samen."""
    bew = sum(r["bewerking"] for r in routes.values())
    door = sum(r["doorlooptijd"] for r in routes.values())
    return bew / door * 100 if door > 0 else None


def in_periode(per_order, dagen, nu=None):
    """Alleen de orders waarvan de laatste bewerking in de laatste 'dagen' dagen stopte."""
    nu = nu or dt.datetime.now()
    grens = nu - dt.timedelta(days=dagen)
    return [po for po in per_order.values() if po["laatste_stop"] >= grens]


# ---------------- Weergave (HTML voor het Dashboard) ----------------
# Elke stap en elke wachttijd is een pijl (chevron); de pijlen sluiten op elkaar aan.
GRIJS = "#8a8d93"
ORANJE_TEKST = "#a35a00"
DONKERROOD = "#D0323A"  # pijlen met de wachttijd: gewone De Gier-rood

ROUTE_CSS = f"""
<style>
.pr-rij {{ display:flex; gap:12px; align-items:stretch; margin-bottom:10px; }}
.pr-kop {{ flex:0 0 150px; border:1px solid #ddd; border-left:4px solid #D0323A;
          border-radius:8px; padding:7px 10px; background:#fff; }}
.pr-keten {{ display:flex; flex:1; align-items:stretch; }}
.pr-pijl {{ flex:1 1 0; min-width:96px; padding:8px 10px 8px 24px; margin-left:-8px;
           clip-path:polygon(0 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 0 100%, 14px 50%); }}
.pr-keten > .pr-pijl:first-child {{ margin-left:0; padding-left:12px;
           clip-path:polygon(0 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 0 100%); }}
.pr-stap {{ background:#f1f1f3; }}
.pr-machine {{ background:#fde9ea; }}
.pr-park {{ background:#e8f1fb; }}
.pr-wacht {{ flex:0 0 92px; min-width:92px; padding-right:16px !important; background:{DONKERROOD}; color:#fff;
            display:flex; flex-direction:column; justify-content:center; }}
.pr-naam {{ font-size:12px; font-weight:700; color:#333; }}
.pr-waarde {{ font-size:18px; font-weight:600; white-space:nowrap; }}
.pr-label {{ font-size:10px; color:{GRIJS}; text-transform:uppercase; letter-spacing:.05em; }}
.pr-wacht .pr-waarde {{ font-size:15px; color:#fff; }}
.pr-wacht .pr-label {{ color:#f3cfd1; }}
.pr-melding {{ font-size:10.5px; color:{ORANJE_TEKST}; margin-top:2px; }}
</style>
"""


def _stap_html(naam, s, route_orders, kleur_pce, toon_pce, toon_dagen):
    if naam in MACHINESTAPPEN:
        waarde, kleur, label, soort = toon_pce(s["pce"]), kleur_pce(s["pce"]), "PCE", "pr-machine"
    else:
        waarde = toon_dagen(s["gem_duur"]) if s["gem_duur"] is not None else "-"
        kleur, label, soort = "#555", "gem. duur", "pr-stap"
        if naam in PARKEERSTAPPEN:
            label, soort = "gem. op plek", "pr-park"
    melding = ""
    if route_orders and s["ontbreekt"] > 0:
        if naam in MACHINESTAPPEN:
            melding = f"⚠ {s['ontbreekt']} van {route_orders} zonder start/stop"
        elif naam == INBOEKEN:
            melding = f"⚠ {s['ontbreekt']} van {route_orders} zonder gereed-datum"
    melding_html = f"<div class='pr-melding'>{melding}</div>" if melding else ""
    return (
        f"<div class='pr-pijl {soort}'><div class='pr-naam'>{naam}</div>"
        f"<div class='pr-waarde' style='color:{kleur}'>{waarde}</div>"
        f"<div class='pr-label'>{label}</div>{melding_html}</div>"
    )


def _wacht_html(minuten, toon_dagen):
    """Donkerrode pijl met de gemiddelde wachttijd vóór de volgende stap."""
    waarde = toon_dagen(minuten) if minuten is not None else "-"
    return (
        "<div class='pr-pijl pr-wacht'>"
        f"<div class='pr-waarde'>{waarde}</div><div class='pr-label'>wachten</div></div>"
    )


def routes_html(routes, kleur_pce, toon_pce, toon_dagen):
    """Alle routes onder elkaar: links de route, rechts de stappen als pijlen,
    met vóór elke machinestap een donkerrode pijl met de wachttijd."""
    rijen = []
    for r in routes.values():
        route = r["route"]
        kop = (
            "<div class='pr-kop'>"
            f"<div style='font-size:13px; font-weight:700'>Route {route['nr']} · {route['naam']}</div>"
            f"<div style='font-size:11px; color:{GRIJS}'>{r['orders']} orders</div>"
            f"<div style='font-size:21px; font-weight:600; color:{kleur_pce(r['pce'])}'>{toon_pce(r['pce'])}</div>"
            "<div class='pr-label'>PCE route</div></div>"
        )
        delen = []
        for i, naam in enumerate(route["stappen"]):
            s = r["stappen"][naam]
            if i > 0 and naam in MACHINESTAPPEN:
                delen.append(_wacht_html(s["gem_wacht_voor"], toon_dagen))
            delen.append(_stap_html(naam, s, r["orders"], kleur_pce, toon_pce, toon_dagen))
        doorzicht = " style='opacity:0.55'" if r["orders"] == 0 else ""
        rijen.append(
            f"<div class='pr-rij'{doorzicht}>{kop}<div class='pr-keten'>{''.join(delen)}</div></div>"
        )
    return (
        ROUTE_CSS
        + "<div style='overflow-x:auto'><div style='min-width:1500px'>"
        + "".join(rijen)
        + "</div></div>"
    )
