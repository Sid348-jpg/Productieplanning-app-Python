# Levertijd berekenen: per order een haalbare leverdatum, binnen de vrije machine-uren.
# Alleen rekenen: de gegevens komen kant-en-klaar binnen (utils/levertijd_gegevens.verzamel),
# hier wordt niets opgehaald of bewaard. De invoer wordt nooit gewijzigd.
#
# Gerekend wordt in hele werkdagen, genummerd vanaf vandaag (0 = eerste werkdag); weekend en
# vrije dagen hebben geen nummer. Een stap bezet hele dagen: hij begint aan het begin van zijn
# eerste dag en stopt aan het einde van zijn laatste dag. Tijden (normen) worden elk naar boven
# afgerond op hele werkdagen, zodat de leverdatum niet te gunstig uitvalt.
import copy
import datetime as dt
import math

from data.bewerkingsplaatsen import groep_van, juiste_plaats, omschrijving_van
from utils.pce import GROEPEN_ZONDER_VOORBEREIDING
from utils.pce_route import AFPERSEN, MATERIAAL, NIET_IN_APP, WASSEN, stap_van

MACHINE = "machine"
UITBESTEDING = "uitbesteding"

# Machinestappen die niet als (2e) bewerking tellen voor de voorrang
GEEN_BEWERKING = {WASSEN, AFPERSEN}

# Machinegroep met een eigen maximale WIP: Vertanden (P60, P90, P200)
WIP_GROEP = "D"

# Een machine is knelpunt in weken waarin hij voor meer dan dit deel vol is
KNELPUNT_VANAF = 0.9

KLEIN = 1e-7  # uren; kleiner is een afrondingsrest


# ---------------- Order ----------------
def _plaats(stap):
    return juiste_plaats(stap.get("plaats") or "").upper()


def _stappen(order):
    """De stappen die meetellen: Controle (CONT01) valt in de tijd 'einde'."""
    return [
        s for s in order.get("stappen") or []
        if not (s.get("soort") == MACHINE and _plaats(s) in NIET_IN_APP)
    ]


def _stapnaam(plaats):
    return stap_van(plaats) or omschrijving_van(plaats) or plaats


def heeft_voorrang(order):
    """True als de order naar uitbesteding gaat of een 2e bewerking heeft
    (meer dan één machinestap, Wassen en Afpersen niet meegeteld)."""
    stappen = _stappen(order)
    if any(s.get("soort") == UITBESTEDING for s in stappen):
        return True
    return sum(
        1 for s in stappen if s.get("soort") == MACHINE and stap_van(_plaats(s)) not in GEEN_BEWERKING
    ) > 1


def _wacht_op_materiaal(order, stappen):
    """Moet er nog materiaal komen? Onbekend: alleen niet als de order met Frezen begint
    (dezelfde regel als bij de PCE)."""
    op_voorraad = order.get("materiaal_op_voorraad")
    if op_voorraad is not None:
        return not op_voorraad
    eerste = stappen[0]
    return not (eerste.get("soort") == MACHINE and groep_van(_plaats(eerste)) in GROEPEN_ZONDER_VOORBEREIDING)


def _is_getal(waarde):
    return (
        isinstance(waarde, (int, float)) and not isinstance(waarde, bool)
        and math.isfinite(waarde) and waarde >= 0
    )


def _hele_dagen(dagen):
    return math.ceil(dagen - KLEIN)


def _keten(order, invoer):
    """
    De order klaarzetten voor het plannen:
    {"stappen": [...], "vroegst": eerste dag waarop de eerste stap kan, "materiaal": dagen of None,
     "einde": dagen, "ontbreekt": [teksten], "gebruikte_normen": [...]}.
    Elke stap: soort, plaats, stap, uren, dagen (uitbesteding) en wacht (dagen na de vorige stap).
    """
    normen = invoer.get("normen") or {}
    ontbreekt, gebruikt = [], []

    def norm(gevonden, wat):
        """Aantal hele werkdagen; ontbreekt de tijd, dan een melding (nooit zelf invullen)."""
        if not gevonden or not _is_getal(gevonden.get("dagen")):
            tekst = f"Geen tijd in de gegevens voor: {wat}"
            if tekst not in ontbreekt:
                ontbreekt.append(tekst)
            return 0
        regel = {"wat": wat, "dagen": gevonden["dagen"], "aantal": gevonden.get("aantal", 0),
                 "bron": gevonden.get("bron", "")}
        if regel not in gebruikt:
            gebruikt.append(regel)
        return _hele_dagen(gevonden["dagen"])

    keten = {"stappen": [], "vroegst": 0, "materiaal": None, "einde": 0,
             "ontbreekt": ontbreekt, "gebruikte_normen": gebruikt}
    stappen = _stappen(order)
    if not stappen:
        ontbreekt.append("Machines en uren: geen eerdere order van dit artikel gevonden met geboekte uren")
        return keten

    if _wacht_op_materiaal(order, stappen):
        invoer_dagen = norm(normen.get("invoer"), "invoer order (start tot materiaal besteld)")
        keten["materiaal"] = norm(normen.get("materiaal"), "materiaal (besteld tot klaar)")
        keten["vroegst"] = invoer_dagen + keten["materiaal"]

    vorige = None
    for s in stappen:
        if s.get("soort") == MACHINE:
            plaats = _plaats(s)
            stap = {"soort": MACHINE, "plaats": plaats, "stap": _stapnaam(plaats),
                    "uren": s.get("uren"), "dagen": None, "wacht": 0}
            if plaats not in (invoer.get("capaciteit") or {}):
                ontbreekt.append(f"Geen capaciteit bekend van bewerkingsplaats {plaats or '(leeg)'}")
            if not _is_getal(stap["uren"]):
                ontbreekt.append(f"Geen uren bekend voor {stap['stap'] or 'bewerking'} op {plaats or '(leeg)'}")
            # Rond uitbesteding is er geen aparte wachttijd: die zit in besteld -> ontvangen
            if vorige and vorige["soort"] == MACHINE:
                stap["wacht"] = norm(
                    (normen.get("wachten") or {}).get((vorige["stap"], stap["stap"])),
                    f"wachten tussen {vorige['stap']} en {stap['stap']}",
                )
        elif s.get("soort") == UITBESTEDING:
            naam = str(s.get("bewerking") or "").strip()
            dagen = norm((normen.get("uitbesteding") or {}).get(naam), f"uitbesteding {naam or '(zonder naam)'}")
            stap = {"soort": UITBESTEDING, "plaats": "", "stap": naam, "uren": 0.0,
                    "dagen": max(1, dagen), "wacht": 0}
        else:
            ontbreekt.append(f"Onbekende soort stap: {s.get('soort')}")
            continue
        keten["stappen"].append(stap)
        vorige = stap

    keten["einde"] = norm(normen.get("einde"), "einde (laatste stop tot productie gereed)")
    return keten


# ---------------- Kalender en vrije uren ----------------
def _week(datum):
    jaar, week, _ = datum.isocalendar()
    return f"{jaar}-{week:02d}"


def _werkdagen(invoer):
    """Alle werkdagen vanaf vandaag t/m de laatste week."""
    weken, vrij = set(invoer["weken"]), invoer.get("vrije_dagen") or ()
    dag, dagen = invoer["vandaag"], []
    # Een week extra kijken: valt vandaag buiten de weken, dan is de lijst gewoon leeg
    for _ in range(7 * (len(weken) + 1)):
        if _week(dag) in weken and dag.isoweekday() <= 5 and dag not in vrij:
            dagen.append(dag)
        dag += dt.timedelta(days=1)
    return dagen


class _Planbord:
    """Vrije uren per dag en WIP per week; hier komen de nieuwe orders bij."""

    def __init__(self, invoer):
        self.weken = list(invoer["weken"])
        self.dagen = _werkdagen(invoer)
        week_nr = {w: i for i, w in enumerate(self.weken)}
        self.week_van_dag = [week_nr[_week(d)] for d in self.dagen]
        self.capaciteit = {
            p: [max(0.0, float(per_week.get(w) or 0)) for w in self.weken]
            for p, per_week in (invoer.get("capaciteit") or {}).items()
        }
        self.gepland = {
            p: [max(0.0, float(((invoer.get("gepland") or {}).get(p) or {}).get(w) or 0)) for w in self.weken]
            for p in self.capaciteit
        }
        self.nieuw = {p: [0.0] * len(self.weken) for p in self.capaciteit}
        self.wip_gepland = [int((invoer.get("wip_gepland") or {}).get(w) or 0) for w in self.weken]
        self.wip_nieuw = [0] * len(self.weken)
        self.wip_max = invoer.get("wip_max")
        self.vertanden_gepland = [int((invoer.get("wip_vertanden_gepland") or {}).get(w) or 0) for w in self.weken]
        self.vertanden_nieuw = [0] * len(self.weken)
        self.vertanden_max = invoer.get("wip_vertanden_max")
        self._verdeel(invoer.get("machines") or {})

    def _verdeel(self, machines):
        """Vrije uren per week (te veel geplande uren schuiven door), gelijk over de werkdagen."""
        self.bezet, self.vrij, self.per_order = {}, {}, {}
        werkdagen = [self.week_van_dag.count(i) for i in range(len(self.weken))]
        for p, capaciteit in self.capaciteit.items():
            over, bezet = 0.0, []
            for i, uren in enumerate(capaciteit):
                over += self.gepland[p][i]
                # Zonder werkdagen (meer) in de week kan er niets gemaakt worden
                gemaakt = min(over, uren) if werkdagen[i] else 0.0
                bezet.append(gemaakt)
                over -= gemaakt
            self.bezet[p] = bezet
            self.vrij[p] = [(capaciteit[i] - bezet[i]) / werkdagen[i] for i in self.week_van_dag]
            # Eén order staat hoogstens op één machine van de plaats
            aantal = max(1, int(machines.get(p) or 1))
            self.per_order[p] = [capaciteit[i] / werkdagen[i] / aantal for i in self.week_van_dag]

    def _vul(self, stap, dagen):
        """Een stap op de vrije uren van 'dagen' (op volgorde) -> (start, eind, {dag: uren}) of None."""
        if stap["soort"] == UITBESTEDING:
            bezet = list(dagen[:stap["dagen"]])
            return (min(bezet), max(bezet), {}) if len(bezet) == stap["dagen"] else None
        rest, uren = stap["uren"], {}
        if rest <= KLEIN:  # 0 uur: wel een dag in de keten, geen beslag op de machine
            return (dagen[0], dagen[0], {}) if len(dagen) else None
        vrij, per_order = self.vrij[stap["plaats"]], self.per_order[stap["plaats"]]
        for dag in dagen:
            deel = min(vrij[dag], per_order[dag], rest)
            if deel <= KLEIN:
                continue
            uren[dag] = deel
            rest -= deel
            if rest <= KLEIN:
                return min(uren), max(uren), uren
        return None

    def vooruit(self, keten):
        """Alles zo vroeg mogelijk, of None als het niet past."""
        plan, dag = [], keten["vroegst"]
        for stap in keten["stappen"]:
            blok = self._vul(stap, range(dag + stap["wacht"], len(self.dagen)))
            if blok is None:
                return None
            plan.append(blok)
            dag = blok[1] + 1
        return plan

    def achteruit(self, keten, laatste):
        """Alles zo laat mogelijk, met de laatste stap klaar op uiterlijk dag 'laatste'."""
        plan = []
        for stap in reversed(keten["stappen"]):
            blok = self._vul(stap, range(laatste, keten["vroegst"] - 1, -1))
            if blok is None:
                return None
            plan.insert(0, blok)
            laatste = blok[0] - 1 - stap["wacht"]
        return plan

    def _wip_weken(self, keten, plan):
        """De weken waarin de order op de vloer is: eerste machinestart t/m einde laatste stap."""
        start = _eerste_machine(keten, plan)
        if start is None:
            return range(0)
        return range(self.week_van_dag[start], self.week_van_dag[plan[-1][1]] + 1)

    def _vertanden_weken(self, keten, plan):
        """De weken waarin de order vóór of op Vertanden is: eerste machinestart t/m einde vertanden."""
        einden = [blok[1] for stap, blok in zip(keten["stappen"], plan)
                  if stap["soort"] == MACHINE and groep_van(stap["plaats"]) == WIP_GROEP]
        if not einden:
            return range(0)
        return range(self.week_van_dag[_eerste_machine(keten, plan)], self.week_van_dag[einden[-1]] + 1)

    def wip_vol(self, keten, plan):
        """Welke maximale WIP houdt de order tegen: 'de hele hal', 'Vertanden' of None (er is plek)."""
        if self.wip_max is not None and any(
            self.wip_gepland[i] + self.wip_nieuw[i] >= self.wip_max for i in self._wip_weken(keten, plan)
        ):
            return "de hele hal"
        if self.vertanden_max is not None and any(
            self.vertanden_gepland[i] + self.vertanden_nieuw[i] >= self.vertanden_max
            for i in self._vertanden_weken(keten, plan)
        ):
            return "Vertanden"
        return None

    def boek(self, keten, plan):
        for i in self._wip_weken(keten, plan):
            self.wip_nieuw[i] += 1
        for i in self._vertanden_weken(keten, plan):
            self.vertanden_nieuw[i] += 1
        for stap, (_, _, uren) in zip(keten["stappen"], plan):
            for dag, deel in uren.items():
                self.vrij[stap["plaats"]][dag] -= deel
                self.nieuw[stap["plaats"]][self.week_van_dag[dag]] += deel


# ---------------- Plannen van één order ----------------
def _eerste_machine(keten, plan):
    return next((blok[0] for stap, blok in zip(keten["stappen"], plan) if stap["soort"] == MACHINE), None)


def _wachtdagen(plan):
    """Werkdagen tussen het einde van een stap en de start van de volgende."""
    return sum(na[0] - voor[1] - 1 for voor, na in zip(plan, plan[1:]))


def _plan_order(bord, keten, gewenst):
    """-> (plan, plan bij direct starten, werkdagen later (min = eerder) gestart door de WIP,
    namen van de volle WIP).
    Past het niet, dan is het plan None en staat er een reden in plaats van de namen."""
    if gewenst and bord.weken and _week(gewenst) > bord.weken[-1]:
        # Zou anders maanden te vroeg gepland worden
        return None, None, 0, f"De gewenste datum ligt na de laatste week die de app vooruit plant ({bord.weken[-1]})"
    direct = bord.vooruit(keten)
    laatste_dag = len(bord.dagen) - 1 - keten["einde"]
    if direct is None or direct[-1][1] > laatste_dag:
        return None, None, 0, "Er zijn niet genoeg vrije machine-uren binnen de weken die de app vooruit plant"
    # Niet eerder klaar dan nodig: passend op de laatste werkdag t/m de gewenste datum
    klaar = direct[-1][1]
    if gewenst:
        op_tijd = sum(1 for d in bord.dagen if d <= gewenst) - 1
        klaar = max(klaar, op_tijd - keten["einde"])
    # Terug vanaf de einddatum: alle stappen zo laat mogelijk, dus zo min mogelijk op de vloer
    zonder_grens = bord.achteruit(keten, klaar)
    # Boven de maximale WIP: eerst dag voor dag eerder klaar (dan blijft de order op tijd), zo dicht
    # mogelijk bij de gewenste datum. Is er eerder geen plek, dan dag voor dag later.
    vol = []
    for einde in [*range(klaar, direct[-1][1] - 1, -1), *range(klaar + 1, laatste_dag + 1)]:
        plan = bord.achteruit(keten, einde)
        naam = bord.wip_vol(keten, plan)
        if naam is None:
            break
        if naam not in vol:
            vol.append(naam)
    else:
        return None, None, 0, f"De maximale WIP is steeds bereikt ({' en '.join(vol)})"
    verschoven = (_eerste_machine(keten, plan) or 0) - (_eerste_machine(keten, zonder_grens) or 0)
    return plan, direct, verschoven, vol


def _blokken(bord, keten, plan):
    blokken = [
        {"soort": stap["soort"], "plaats": stap["plaats"], "stap": stap["stap"], "uren": float(stap["uren"]),
         "start": bord.dagen[start], "eind": bord.dagen[eind]}
        for stap, (start, eind, _) in zip(keten["stappen"], plan)
    ]
    if keten["materiaal"]:
        start = plan[0][0]
        blokken.insert(0, {"soort": "materiaal", "plaats": "", "stap": MATERIAAL, "uren": 0.0,
                           "start": bord.dagen[start - keten["materiaal"]], "eind": bord.dagen[start - 1]})
    return blokken


def _bereken_order(order, invoer, bord):
    keten = _keten(order, invoer)
    uitkomst = {
        **copy.deepcopy(order),
        "voorrang": heeft_voorrang(order),
        "status": "onvolledig" if keten["ontbreekt"] else "past_niet",
        "ontbreekt": keten["ontbreekt"],
        "blokken": [],
        "materiaal_bestellen": None, "eerste_start": None, "leverdatum": None,
        "levertijd_werkdagen": None, "dagen_later": None,
        "wacht_voorstel": 0, "wacht_direct": 0, "wip_verschoven": 0, "wip_vol": [], "reden": "",
        "gebruikte_normen": keten["gebruikte_normen"],
    }
    if keten["ontbreekt"]:
        return uitkomst
    gewenst = order.get("gewenst")
    plan, direct, verschoven, vol = _plan_order(bord, keten, gewenst)
    if plan is None:
        uitkomst["reden"] = vol
        return uitkomst

    bord.boek(keten, plan)
    eerste = _eerste_machine(keten, plan)
    lever = plan[-1][1] + keten["einde"]
    leverdatum = bord.dagen[lever]
    uitkomst.update({
        "status": "ok",
        "blokken": _blokken(bord, keten, plan),
        "eerste_start": None if eerste is None else bord.dagen[eerste],
        "leverdatum": leverdatum,
        "levertijd_werkdagen": lever + 1,  # vandaag telt mee
        "dagen_later": max(0, (leverdatum - gewenst).days) if gewenst else None,
        "wacht_voorstel": _wachtdagen(plan),
        # Direct starten: ook het wachten vóór de eerste stap, vanaf het materiaal klaar is
        "wacht_direct": _wachtdagen(direct) + direct[0][0] - keten["vroegst"],
        "wip_verschoven": verschoven,
        "wip_vol": vol,
    })
    if keten["materiaal"] is not None:
        uitkomst["materiaal_bestellen"] = bord.dagen[plan[0][0] - keten["materiaal"]]
    return uitkomst


# ---------------- Alle orders ----------------
def _knelpunt(bord):
    """De plaats met de meeste weken boven KNELPUNT_VANAF (bij gelijk: de volste) en de laatste
    van die weken. Gerekend met de doorgeschoven uren en de nieuwe orders."""
    beste = None
    for p, capaciteit in bord.capaciteit.items():
        deel = {
            i: (bord.bezet[p][i] + bord.nieuw[p][i]) / uren for i, uren in enumerate(capaciteit) if uren > 0
        }
        druk = [i for i, d in deel.items() if d > KNELPUNT_VANAF + KLEIN]
        if druk:
            score = (len(druk), sum(deel[i] for i in druk))
            if beste is None or score > beste[0]:
                beste = (score, p, bord.weken[druk[-1]])
    return (beste[1], beste[2]) if beste else (None, None)


def _kpi(orders, bord):
    wip = [g + n for g, n in zip(bord.wip_gepland, bord.wip_nieuw)]
    hoogste = max(wip, default=0)
    knelpunt, tot_week = _knelpunt(bord)
    return {
        "op_tijd": sum(1 for o in orders if o["dagen_later"] == 0),
        "met_datum": sum(1 for o in orders if o.get("gewenst")),
        "totaal": len(orders),
        "knelpunt": knelpunt,
        "knelpunt_tot_week": tot_week,
        "wacht_voorstel": sum(o["wacht_voorstel"] for o in orders),
        "wacht_direct": sum(o["wacht_direct"] for o in orders),
        "wip_hoogste": hoogste,
        "wip_hoogste_week": bord.weken[wip.index(hoogste)] if hoogste else None,
    }


def _volgorde(order, invoer):
    """
    Sorteersleutel: eerst voorrang (2e bewerking of uitbesteding). Daarbinnen eerst de orders zonder
    gewenste datum, of met een datum die al voorbij is, waarvan de voorraad onder het minimum zit
    (het grootste tekort eerst); dan de vroegste gewenste datum; zonder datum en tekort achteraan.
    """
    gewenst = order.get("gewenst")
    tekort = (invoer.get("tekort") or {}).get(order.get("artikel"))
    if tekort is not None and (gewenst is None or gewenst < invoer["vandaag"]):
        return not heeft_voorrang(order), 0, -tekort, gewenst or dt.date.max
    return not heeft_voorrang(order), 1, 0, gewenst or dt.date.max


def bereken(orders, invoer):
    """
    Voorstel per order (in de volgorde waarin ze gepland zijn), de machinebezetting en de WIP
    per week. Volgorde: zie _volgorde, daarna zoals aangeleverd.
    """
    bord = _Planbord(invoer)
    volgorde = sorted(orders or [], key=lambda o: _volgorde(o, invoer))
    uitkomst = [_bereken_order(o, invoer, bord) for o in volgorde]
    return {
        "vandaag": invoer["vandaag"],
        "waarschuwingen": list(invoer.get("waarschuwingen") or []),
        "weken": list(bord.weken),
        "orders": uitkomst,
        "bezetting": {
            p: {
                w: {"capaciteit": bord.capaciteit[p][i], "gepland": bord.gepland[p][i],
                    "nieuw": round(bord.nieuw[p][i], 6)}
                for i, w in enumerate(bord.weken)
            }
            for p in bord.capaciteit
        },
        "wip": {
            w: {"gepland": bord.wip_gepland[i], "nieuw": bord.wip_nieuw[i]} for i, w in enumerate(bord.weken)
        },
        "wip_max": bord.wip_max,
        "wip_vertanden": {
            w: {"gepland": bord.vertanden_gepland[i], "nieuw": bord.vertanden_nieuw[i]}
            for i, w in enumerate(bord.weken)
        },
        "wip_vertanden_max": bord.vertanden_max,
        "kpi": _kpi(uitkomst, bord),
    }
