# Gegevens voor "Levertijd berekenen": haalt de bronnen op en zet ze klaar voor
# utils/levertijd.py (capaciteit, geplande uren, orders op de vloer en normen).
#
# Het rekenwerk staat in zuivere functies (zonder Streamlit en database); onderaan staat het
# ophalen en 'verzamel', dat alles samenvoegt.
# Normen komen alleen uit echte datums. Is een bron leeg of niet bereikbaar, dan is de norm
# None (of ontbreekt hij); er wordt nooit een standaardtijd ingevuld.
import datetime as dt
import re
import statistics

import streamlit as st

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, groep_van, juiste_plaats
from data.machines import aantal_machines
from utils import pce
from utils.artikel_route import (
    KOPPELING, boekingen_per_calculatie, dagen_uitbesteed, eerdere_orders, stappen_voor, uitbesteding_naam,
)
from utils.levertijd import WIP_GROEP
from utils.opslag import ONTHOUDEN, bewaar_gegevens, data_versie, laad_gegevens
from utils.pce import basis_nummer, is_wassen, lees_invoer, lokale_tijd
from utils.pce_route import AFPERSEN, BROOTSEN, DRAAIEN, EMAG_EISELE, FREZEN, VERTANDEN, WASSEN, stap_van
from utils.prio import urgentie, voorraad_per_artikel
from utils.status import GEREED, _haal_tabel, _haal_tabel_uit_supabase, beschikbaar_deel, laad_stilstanden, status_per_bewerking
from utils.vrije_dagen import laad_vrije_dagen_rijen
from utils.werktijd import dag_venster, is_dagdienst_week, rooster_minuten

AANTAL_WEKEN = 26  # de huidige week + 25 weken
WERKDAGEN_PER_WEEK = 5
DEEL_DAGDIENST = 0.5  # laatste twee weken van het jaar: helft van de uren (gekozen door de gebruiker)
INSTELLINGEN = "levertijd_instellingen"
# Maximale WIP zolang de beheerder nog niets heeft opgeslagen (gekozen door de gebruiker, 27-12-2026)
WIP_MAX_BEGIN = 55
WIP_VERTANDEN_BEGIN = 25

# Machinegroepen die een order tot verspaningsorder maken (voor de WIP). Wassen en Afpersen
# tellen wel als stap van zo'n order; een order met alleen wassen of assemblage telt niet mee.
VERSPANING_GROEPEN = {"A", "B", "C", "D", "E", "I"}

BRON_INVOER = "Bemet: InProductieDatum/datum invoer tot inkoop besteld"
BRON_MATERIAAL = "Bemet: inkoop besteld tot ontvangen"
BRON_WACHTEN = "App: order stoppen tot starten van de volgende bewerking"
BRON_UREN = "Bemet: geproduceerde uren, laatste boeking tot eerste boeking van de volgende bewerking"
BRON_UITBESTEDING = "Bemet: laatste geboekte bewerking tot ontvangen van de leverancier"


# ---------------- Weken en werkdagen ----------------
def week_code(datum):
    jaar, week, _ = datum.isocalendar()
    return f"{jaar}-{week:02d}"


def weken_vanaf(vandaag, aantal=AANTAL_WEKEN):
    """De huidige week en de weken erna, als 'JJJJ-WW'."""
    return [week_code(vandaag + dt.timedelta(weeks=i)) for i in range(aantal)]


def werkdagen_van(week, vrije_dagen=(), vanaf=None):
    """De werkdagen (ma-vr, geen vrije dag) van een week, eventueel pas vanaf een datum."""
    jaar, nummer = map(int, week.split("-"))
    maandag = dt.date.fromisocalendar(jaar, nummer, 1)
    dagen = [maandag + dt.timedelta(days=i) for i in range(WERKDAGEN_PER_WEEK)]
    return [d for d in dagen if d not in vrije_dagen and (vanaf is None or d >= vanaf)]


def werkdagen_tussen_datums(van, tot, vrije_dagen=()):
    """Aantal werkdagen na 'van' t/m 'tot' (hele datums): dezelfde dag = 0, de volgende werkdag = 1."""
    dagen, dag = 0, van
    while dag < tot:
        dag += dt.timedelta(days=1)
        if dag.isoweekday() <= WERKDAGEN_PER_WEEK and dag not in vrije_dagen:
            dagen += 1
    return dagen


def werkdagen_tussen_tijden(van, tot, vrije_dagen=()):
    """
    Werkdagen tussen twee tijdstippen, met delen van een dag, binnen het rooster. Elke werkdag telt
    even zwaar, ook de korte dagen in de laatste weken van het jaar. 'tot' vóór 'van' = 0.
    """
    dagen, dag = 0.0, van.date()
    while dag <= tot.date():
        venster = dag_venster(dag, vrije_dagen)
        if venster:
            begin = max(van, dt.datetime.combine(dag, dt.time.min))
            einde = min(tot, dt.datetime.combine(dag + dt.timedelta(days=1), dt.time.min))
            # Een einde om middernacht hoort nog bij deze dag; rooster_minuten kijkt daar 0 min verder
            dagen += rooster_minuten(begin, einde, vrije_dagen) / venster["netto"]
        dag += dt.timedelta(days=1)
    return dagen


# ---------------- Capaciteit ----------------
def _stil_per_werkdag(stilstanden, weken, vrije_dagen, vandaag):
    """Storing en onderhoud in stukken per resterende werkdag, zodat voorbije en vrije dagen
    niet nog een keer van de capaciteit af gaan."""
    stukken = []
    dagen = [d for w in weken for d in werkdagen_van(w, vrije_dagen, vandaag)]
    for s in stilstanden:
        for dag in dagen:
            begin = dt.datetime.combine(dag, dt.time.min)
            start, eind = max(s["start"], begin), min(s["eind"], begin + dt.timedelta(days=1))
            if start < eind:
                stukken.append({**s, "start": start, "eind": eind})
    return stukken


def bereken_capaciteit(weken, vrije_dagen, stilstanden, vandaag, plaatsen=BEWERKINGSPLAATSEN):
    """
    {plaats: {week: uren}}: WeekCapa naar rato van de werkdagen (huidige week: alleen vandaag en
    later), min storing en onderhoud. In de laatste twee weken van het jaar (alleen dagdienst) geldt
    DEEL_DAGDIENST van de uren. Reservemachines en plaatsen zonder capaciteit staan er niet in.
    """
    stukken = _stil_per_werkdag(stilstanden, weken, vrije_dagen, vandaag)
    uitkomst = {}
    for b in plaatsen:
        if b.get("reserve") or b["week_capa"] <= 0:
            continue
        van_plaats = [s for s in stukken if s["plaats"] == b["plaats"]]
        uitkomst[b["plaats"]] = {}
        for week in weken:
            deel = len(werkdagen_van(week, vrije_dagen, vandaag)) / WERKDAGEN_PER_WEEK
            if van_plaats:
                deel -= 1 - beschikbaar_deel(b["plaats"], week, van_plaats)
            if is_dagdienst_week(dt.date.fromisocalendar(*map(int, week.split("-")), 1)):
                deel *= DEEL_DAGDIENST
            uitkomst[b["plaats"]][week] = round(b["week_capa"] * max(0.0, deel), 4)
    return uitkomst


# ---------------- Planning ----------------
def open_regels(planning):
    """
    Regels van status_per_bewerking (woordenboeken) -> de bewerkingen die nog moeten gebeuren:
    [{"order" (basisnummer), "plaats", "week", "uren"}]. Gereed gemelde bewerkingen, regels zonder
    geldige week en regels zonder uren vallen weg.
    """
    regels = []
    for r in planning:
        week = str(r.get("week") or "").strip()
        try:
            uren = float(r.get("uren") or 0)
        except (TypeError, ValueError):
            continue
        plaats = juiste_plaats(r.get("plaats") or "").upper()
        if r.get("app_status") == GEREED or not re.fullmatch(r"\d{4}-\d{2}", week) or not plaats or not uren > 0:
            continue
        regels.append({"order": basis_nummer(r.get("productienummer")), "plaats": plaats, "week": week, "uren": uren})
    return regels


def bereken_gepland(regels, weken):
    """{plaats: {week: uren}}; achterstand telt bij de huidige week, na de laatste week telt niet mee."""
    uitkomst = {}
    for r in regels:
        week = max(r["week"], weken[0])
        if week <= weken[-1]:
            per_week = uitkomst.setdefault(r["plaats"], {})
            per_week[week] = per_week.get(week, 0.0) + r["uren"]
    return uitkomst


def _routes(routes_lijst):
    """Bewaarde Bemet-routes -> {basisnummer: {plaats: startdatum}}."""
    uitkomst = {}
    for r in routes_lijst or []:
        ops = uitkomst.setdefault(basis_nummer(r.get("po")), {})
        for o in r.get("ops") or []:
            plaats = juiste_plaats(o.get("plaats") or "").upper()
            if plaats:
                ops[plaats] = str(o.get("start") or "")
    return uitkomst


def bereken_wip_gepland(planning, routes_lijst, gestarte_orders, weken, vrije_dagen=(), vandaag=None, groep=None):
    """
    {week: aantal orders dat die week op de vloer is}, uit de orders in de weekbezetting.

    - Een order telt van de start van zijn eerste bewerking t/m de laatste geplande week waarin nog
      een stap open staat, ook in de weken ertussen waarin hij ligt te wachten.
    - Al gestart = in de app gestart (gestarte_orders, basisnummers), óf een bewerking uit de
      bewaarde Bemet-route staat niet meer in de weekbezetting (dan is die klaar): telt vanaf nu.
    - Nog niet gestart: telt vanaf de eerste geplande week.
    - Achterstand telt in de eerste week waarin nog gewerkt wordt.
    - Alleen orders met minstens één verspanende bewerking (VERSPANING_GROEPEN).
    - Met 'groep' (bijv. "D" Vertanden): alleen orders die daar nog heen moeten, t/m de laatste week
      met een open stap in die groep (dus ook de orders die er nog vóór liggen).

    Waarom zo: de InProductieDatum is de dag van vrijgeven, vaak weken vóór de eerste machine, en
    "Productie gereed" is een geplande datum. Daarmee tellen er orders mee die nog niet op de vloer
    zijn, en verkeerde einddatums. Eerste machinestart t/m laatste stap is ook hoe utils/levertijd.py
    de nieuwe orders telt, dus het bestaande en het nieuwe aantal zijn bij elkaar op te tellen.

    Let op: het aantal is na de eerste weken eerder te laag dan te hoog. Achterstand geldt hier als
    in één week weggewerkt, en orders die nog niet in de weekbezetting staan ontbreken.
    """
    vandaag = vandaag or dt.date.min
    eerste = next((w for w in weken if werkdagen_van(w, vrije_dagen, vandaag)), weken[0])
    routes = _routes(routes_lijst)
    in_planning, open_weken, groep_weken = {}, {}, {}
    for r in planning:
        in_planning.setdefault(basis_nummer(r.get("productienummer")), set()).add(
            juiste_plaats(r.get("plaats") or "").upper())
    for r in open_regels(planning):
        open_weken.setdefault(r["order"], []).append(max(r["week"], eerste))
        if groep_van(r["plaats"]) == groep:
            groep_weken.setdefault(r["order"], []).append(max(r["week"], eerste))

    aantal = dict.fromkeys(weken, 0)
    for order, geplande_weken in open_weken.items():
        route = set(routes.get(order, {}))
        if not any(groep_van(p) in VERSPANING_GROEPEN for p in in_planning[order] | route):
            continue
        gestart = order in gestarte_orders or bool(route - in_planning[order])
        begin = eerste if gestart else min(geplande_weken)
        einde = max(geplande_weken if groep is None else groep_weken.get(order, [""]))
        for week in weken:
            if begin <= week <= einde:
                aantal[week] += 1
    return aantal


# ---------------- Normen ----------------
def maak_norm(dagen, bron):
    """Waarnemingen (werkdagen) -> norm met de mediaan, of None als er geen waarnemingen zijn."""
    dagen = list(dagen)
    if not dagen:
        return None
    return {"dagen": round(float(statistics.median(dagen)), 2), "aantal": len(dagen), "bron": bron}


def _datum(waarde):
    tijd = lees_invoer(waarde)
    return tijd.date() if tijd else None


def _inkoop_datums(inkoop):
    """Per basisnummer één keer (besteld, ontvangen of None), alleen met een echte besteldatum."""
    uitkomst = {}
    for r in inkoop:
        nr, besteld = basis_nummer(r.get("productienummer")), _datum(r.get("inkoop_besteld"))
        if nr and besteld:
            uitkomst.setdefault(nr, (besteld, _datum(r.get("ontvangen"))))
    return uitkomst


def norm_invoer(inkoop, inproductie, invoer, vrije_dagen=()):
    """
    Startdatum -> inkoop besteld, alleen voor orders met een echte inkoopregel. Startdatum zoals bij
    de PCE: InProductieDatum, anders datum invoer. Besteld vóór de start = 0 dagen.
    """
    dagen = []
    for nr, (besteld, _) in _inkoop_datums(inkoop).items():
        start = inproductie.get(nr) or invoer.get(nr)
        if start:
            dagen.append(werkdagen_tussen_datums(start.date(), besteld, vrije_dagen))
    return maak_norm(dagen, BRON_INVOER)


def norm_materiaal(inkoop, vrije_dagen=(), vandaag=None):
    """
    Inkoop besteld -> materiaal klaar, alleen als alles echt ontvangen is. 'materiaal_klaar' uit de
    tabel is niet bruikbaar: zonder ontvangst staat daar de verwachte datum in.
    """
    return maak_norm(
        (werkdagen_tussen_datums(besteld, ontvangen, vrije_dagen)
         for besteld, ontvangen in _inkoop_datums(inkoop).values()
         if ontvangen and besteld <= ontvangen <= (vandaag or dt.date.max)),
        BRON_MATERIAAL,
    )


def normen_uitbesteding(regels, koppeling, boekingen, vrije_dagen=(), vandaag=None):
    """{bewerking: norm} uit de laatste geboekte bewerking -> ontvangen van de leverancier. Hier zit
    dus ook het wachten op verzenden en het vervoer in."""
    dagen = {}
    for naam, laatste, ontvangen in dagen_uitbesteed(regels, koppeling, boekingen):
        if ontvangen <= (vandaag or dt.date.max):
            dagen.setdefault(naam, []).append(werkdagen_tussen_datums(laatste, ontvangen, vrije_dagen))
    return {naam: maak_norm(waarden, BRON_UITBESTEDING) for naam, waarden in dagen.items()}


def bewerkingen_per_order(starts):
    """
    Regels uit order_starts -> {basisnummer: [{"plaats", "start", "stop"}]} op volgorde van starten.
    start = eerste keer gestart, stop = laatste keer gestopt (None als hij nog draait).
    """
    per_bewerking = {}
    for s in starts:
        nr = basis_nummer(s.get("productieordernr"))
        plaats = juiste_plaats(s.get("bewerkingsplaats") or s.get("machine") or "").upper()
        start, stop = lokale_tijd(s.get("gestart_op")), lokale_tijd(s.get("gestopt_op"))
        if nr and plaats and start:
            per_bewerking.setdefault((nr, plaats), []).append((start, stop))
    uitkomst = {}
    for (nr, plaats), runs in per_bewerking.items():
        stops = [stop for _, stop in runs]
        uitkomst.setdefault(nr, []).append(
            {"plaats": plaats, "start": min(start for start, _ in runs), "stop": None if None in stops else max(stops)})
    for ops in uitkomst.values():
        ops.sort(key=lambda o: o["start"])
    return uitkomst


def normen_wachten(starts, gereed, routes_lijst=(), vrije_dagen=()):
    """
    {(van_stap, naar_stap): norm} uit stop vorige bewerking -> start volgende, dezelfde meting als
    bij de PCE. gereed = {(basisnummer, plaats)} van de gereed gemelde bewerkingen.

    - De vorige bewerking moet klaar zijn: gereed gemeld, of (Wassen) gestopt.
    - Staat er volgens de Bemet-route een stap tussen die niet in de app gestart is, dan telt de
      overgang niet: die tijd is dan geen wachten.
    - Overlappen de bewerkingen, dan is het wachten 0 dagen.

    Let op: hier zit de wachtrij voor de volgende machine al in.
    """
    routes = _routes(routes_lijst)
    dagen = {}
    for nr, ops in bewerkingen_per_order(starts).items():
        route, gestart = routes.get(nr, {}), {o["plaats"] for o in ops}
        for vorige, volgende in zip(ops, ops[1:]):
            van, naar = stap_van(vorige["plaats"]), stap_van(volgende["plaats"])
            klaar = is_wassen(vorige["plaats"]) or (nr, vorige["plaats"]) in gereed
            if not van or not naar or not klaar or vorige["stop"] is None:
                continue
            begin, einde = route.get(vorige["plaats"]), route.get(volgende["plaats"])
            if begin and einde and any(begin < start < einde for p, start in route.items() if p not in gestart):
                continue
            dagen.setdefault((van, naar), []).append(
                werkdagen_tussen_tijden(vorige["stop"], volgende["start"], vrije_dagen))
    return {overgang: maak_norm(waarden, BRON_WACHTEN) for overgang, waarden in dagen.items()}


# Volgorde van stappen die op dezelfde dag voor het eerst geboekt zijn
_STAP_VOLGORDE = [EMAG_EISELE, DRAAIEN, FREZEN, VERTANDEN, BROOTSEN, AFPERSEN, WASSEN]


def normen_wachten_uren(geproduceerd, vrije_dagen=()):
    """
    {(van_stap, naar_stap): norm} uit de geproduceerde uren (AO_TIJDR): per calculatienummer de hele
    werkdagen tussen de laatste boeking van een bewerking en de eerste van de volgende. De dag erna
    of overlap = 0 dagen.

    Let op: ook hier zit de wachtrij in, en uitbesteding tussen de stappen is niet te zien.
    """
    per_nummer = {}
    for r in geproduceerd or []:
        nr, datum = str(r.get("calculatienummer") or "").strip(), _datum(r.get("datum"))
        plaats = juiste_plaats(r.get("bewerkingsplaats") or "").upper()
        if nr and datum and stap_van(plaats):
            eerste, laatste = per_nummer.setdefault(nr, {}).get(plaats, (datum, datum))
            per_nummer[nr][plaats] = (min(eerste, datum), max(laatste, datum))
    dagen = {}
    for plaatsen in per_nummer.values():
        ops = sorted((eerste, _STAP_VOLGORDE.index(stap_van(p)), laatste, stap_van(p))
                     for p, (eerste, laatste) in plaatsen.items())
        for (_, _, laatste, van), (eerste, _, _, naar) in zip(ops, ops[1:]):
            dagen.setdefault((van, naar), []).append(
                max(0, werkdagen_tussen_datums(laatste, eerste, vrije_dagen) - 1))
    return {overgang: maak_norm(waarden, BRON_UREN) for overgang, waarden in dagen.items()}


# Gekozen door de gebruiker (28-12-2026): 1 werkdag. De tijd van de laatste stop tot productie gereed staat in geen enkele bron: 'Productie gereed' uit
# DO_ORDER is de geplande datum (zie Rules/import-order-history-do-order.md) en verandert niet als de
# order klaar is.
NORM_EINDE = {"dagen": 1, "aantal": "vast", "bron": "Afgesproken: 1 werkdag na de laatste bewerking"}


# ---------------- Ophalen ----------------
def _haal_stukken(tabel, kolommen, volgorde):
    """Een tabel in stukken van 1000 ophalen; een fout gaat door naar de aanroeper."""
    regels, van, stap = [], 0, 1000
    while True:
        data = (
            st.session_state.supabase.table(tabel).select(kolommen).order(volgorde)
            .range(van, van + stap - 1).execute().data or []
        )
        regels.extend(data)
        if len(data) < stap:
            return regels
        van += stap


# Geen try/except in de onthouden functies: bij een fout onthoudt Streamlit niets
@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _inkoop(versie):
    return _haal_stukken("inkoop_levertijden", "productienummer, inkoop_besteld, ontvangen", "productienummer")


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _uitbesteding(versie):
    return _haal_stukken("uitbesteding", "productienummer, omschrijving, ontvangen, open", "sleutel")


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _afgeronde_orders(versie):
    return [r for r in _haal_stukken(
        "orderhistorie", "productienummer, artikelnummer, geproduceerd, geproduceerd_ja, inproductiedatum",
        "productienummer") if r.get("geproduceerd_ja")]


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _boekingen(versie):
    return boekingen_per_calculatie(laad_gegevens("geproduceerd")[0])


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _invoerdatums(versie):
    return pce.invoerdatums()


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _vrije_dagen(versie):
    return {dt.date.fromisoformat(r["datum"]) for r in laad_vrije_dagen_rijen()}


def _probeer(haal, anders):
    """Uitkomst van een bron, of 'anders' als die niet bereikbaar is."""
    try:
        return haal(data_versie())
    except Exception:
        return anders


def _tabel_regels(naam):
    """Tabel zoals de status hem al ophaalt (samen onthouden), als regels met None voor lege vakjes."""
    tabel = _haal_tabel(naam)
    return [] if tabel.empty else tabel.astype(object).where(tabel.notna(), None).to_dict("records")


def bereken_tekort(voorraad_rijen):
    """{artikel: deel van het minimum dat ontbreekt}, alleen artikelen onder hun minimum
    (0,5 = de helft; boven 1 = voorraad onder nul). Zonder minimum telt een artikel niet mee."""
    uitkomst = {}
    for artikel, (voorraad, minimum) in voorraad_per_artikel(voorraad_rijen).items():
        if urgentie(voorraad, minimum) in (1, 2):
            uitkomst[artikel] = (float(minimum) - float(voorraad)) / float(minimum)
    return uitkomst


# Bronnen die de vrije uren bepalen: ontbreekt er een, dan kloppen de datums niet
NODIG = {
    "storingen": "storingen en onderhoud",
    "afkeur_registraties": "gereed gemelde bewerkingen",
    "order_starts": "gestarte orders",
    "order_verplaatsingen": "verplaatste bewerkingen",
}


def ontbrekende_bronnen():
    """Namen van de bronnen die nu niet op te halen zijn (de status geeft dan stil een lege tabel)."""
    weg = []
    for tabel, naam in NODIG.items():
        try:
            _haal_tabel_uit_supabase(tabel)  # al onthouden als het ophalen lukte
        except Exception:
            weg.append(naam)
    try:
        _vrije_dagen(data_versie())
    except Exception:
        weg.append("vrije dagen")
    return weg


def lees_wip_max():
    """(maximale WIP van de hele hal, maximale WIP van Vertanden); None = geen grens.
    Is er nog niets opgeslagen, dan gelden WIP_MAX_BEGIN en WIP_VERTANDEN_BEGIN."""
    data, _ = laad_gegevens(INSTELLINGEN)
    bewaard = data[0] if data else {}
    hal = bewaard.get("wip_max", WIP_MAX_BEGIN)
    vertanden = bewaard.get("wip_vertanden_max", WIP_VERTANDEN_BEGIN)
    return int(hal) if hal else None, int(vertanden) if vertanden else None


def bewaar_wip_max(hal, vertanden):
    """Beide maxima bewaren (hele getallen vanaf 1); None = geen grens."""
    for waarde in (hal, vertanden):
        if waarde is not None and (isinstance(waarde, bool) or not isinstance(waarde, int) or waarde < 1):
            raise ValueError("De maximale WIP is een heel getal vanaf 1, of leeg.")
    bewaar_gegevens(INSTELLINGEN, [{"wip_max": hal, "wip_vertanden_max": vertanden}])


def vul_stappen(orders):
    """Orders zonder stappen (de Bemet-export noemt geen machines) aanvullen met de machines, uren en
    uitbesteding van eerdere orders van hetzelfde artikel. Onbekend artikel: de stappen blijven leeg."""
    if all(o.get("stappen") for o in orders):
        return orders
    versie = data_versie()
    historie = _afgeronde_orders(versie)
    per_artikel = eerdere_orders(laad_gegevens(KOPPELING)[0], historie, _boekingen(versie))
    artikel_van = {basis_nummer(o["productienummer"]): str(o["artikelnummer"]).strip() for o in historie}
    uitbesteed = {}
    for r in _probeer(_uitbesteding, []):
        artikel = artikel_van.get(basis_nummer(r.get("productienummer")))
        if artikel:
            uitbesteed.setdefault(artikel, []).append(uitbesteding_naam(r.get("omschrijving")))
    uitkomst = []
    for o in orders:
        eerder = per_artikel.get(o["artikel"], [])
        if not o.get("stappen") and eerder:
            o = {**o, "eerdere_orders": len(eerder),
                 "stappen": stappen_voor(o["artikel"], o["aantal"], eerder, uitbesteed.get(o["artikel"], ()))}
        uitkomst.append(o)
    return uitkomst


# ---------------- Alles samen ----------------
def verzamel(vandaag=None):
    """Alle invoer voor utils/levertijd.bereken. Zonder weekbezetting een fout: dan zou elke
    machine leeg lijken en klopt geen enkele leverdatum."""
    vandaag = vandaag or dt.datetime.now(pce.AMS).date()
    weken = weken_vanaf(vandaag)

    tabel = status_per_bewerking()
    if tabel.empty:
        raise RuntimeError("Er is geen weekbezetting gevonden. Importeer eerst de weekbezetting (Gegevensbeheer).")
    planning = tabel[["productienummer", "plaats", "week", "uren", "app_status"]].to_dict("records")

    vrij = _probeer(_vrije_dagen, set())
    routes, _ = laad_gegevens("routes")
    starts = _tabel_regels("order_starts")
    gestart = {basis_nummer(s.get("productieordernr")) for s in starts if s.get("buiten_status") is not True}
    gereed = {
        (basis_nummer(r.get("productieordernr")), juiste_plaats(r.get("bewerkingsplaats") or "").upper())
        for r in _tabel_regels("afkeur_registraties") if r.get("gereed") is True
    }

    inkoop = _probeer(_inkoop, [])
    # Zelfde onthouden tabel als de PCE; niet bereikbaar = geen norm voor invoer
    datums = _probeer(pce._orderhistorie_datums, None) if inkoop else None
    capaciteit = bereken_capaciteit(weken, vrij, laad_stilstanden(), vandaag)
    wip_max, wip_vertanden_max = lees_wip_max()
    return {
        "vandaag": vandaag,
        "vrije_dagen": vrij,
        "waarschuwingen": [f"Niet opgehaald: {naam}. De vrije uren en leverdatums kunnen daardoor niet kloppen."
                           for naam in ontbrekende_bronnen()],
        "weken": weken,
        "capaciteit": capaciteit,
        "tekort": bereken_tekort(laad_gegevens("voorraad")[0]),
        "gepland": bereken_gepland(open_regels(planning), weken),
        "machines": {plaats: aantal_machines(plaats) for plaats in capaciteit},
        "wip_gepland": bereken_wip_gepland(planning, routes, gestart, weken, vrij, vandaag),
        "wip_max": wip_max,
        "wip_vertanden_gepland": bereken_wip_gepland(planning, routes, gestart, weken, vrij, vandaag, groep=WIP_GROEP),
        "wip_vertanden_max": wip_vertanden_max,
        "normen": {
            "invoer": norm_invoer(inkoop, datums[0], _probeer(_invoerdatums, {}), vrij) if datums else None,
            "materiaal": norm_materiaal(inkoop, vrij, vandaag),
            # Metingen uit de app gaan voor; wat daar ontbreekt komt uit de geproduceerde uren
            "wachten": {**normen_wachten_uren(laad_gegevens("geproduceerd")[0], vrij),
                        **normen_wachten(starts, gereed, routes, vrij)},
            "einde": NORM_EINDE,
            "uitbesteding": normen_uitbesteding(
                _probeer(_uitbesteding, []), laad_gegevens(KOPPELING)[0], _probeer(_boekingen, {}), vrij, vandaag),
        },
    }
