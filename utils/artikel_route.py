# Machines, uren en uitbesteding per artikel, afgeleid uit eerdere orders. Alleen rekenen, geen database.
#
# De geproduceerde uren (AO_TIJDR) staan per calculatienummer, de orders per productienummer. Bestanden
# waar beide nummers in staan (TOTINKOOP, OI_INPRO, eventueel DO_ORDER) geven de koppeling. Zo is per
# afgeronde order bekend op welke machines hij liep, hoeveel uur dat kostte en wanneer.
import datetime as dt
import math
import re
import statistics

from data.bewerkingsplaatsen import groep_van, juiste_plaats, week_capa_van, PER_PLAATS
from utils.importeren import datum_naar_iso, knip_op_kopregel
from utils.pce_route import NIET_IN_APP
from utils.uitbesteding import harderij_volgens_artikel

KOPPELING = "calculatie_koppeling"  # naam in de tabel gegevens: {productienummer: calculatienummer}
KOLOMMEN_PRODUCTIE = ("Productienr", "ProductieNummer", "Productienummer")
KOLOMMEN_CALCULATIE = ("CalcNr", "CalculatieNr", "Calculatienummer", "CalculatieNummer")

# Zoveel eerdere orders, met het aantal stuks dat het dichtst bij de nieuwe order ligt, bepalen de uren
AANTAL_ORDERS = 3
# Machines van deze groepen zijn onderling uitwisselbaar: samen één bewerking
SAMEN = {"A", "C", "D", "G"}
VOLGORDE = "ABCDEIH"  # bewerkingen die op dezelfde dag begonnen; daarna de rest, Wassen als laatste


# ---------------- Koppeling ----------------
def _basis(nummer):
    return str(nummer or "").split("/")[0].strip()


def lees_koppeling(tekst):
    """{productienummer (zonder /001): calculatienummer} uit een Bemet-export; {} als de kolommen ontbreken."""
    for productie in KOLOMMEN_PRODUCTIE:
        try:
            rijen, kolommen = knip_op_kopregel(tekst, productie, "Bemet")
        except ValueError:
            continue
        calculatie = next((k for k in KOLOMMEN_CALCULATIE if k in kolommen), None)
        if productie in kolommen and calculatie:
            return {_basis(r[productie]): r[calculatie] for r in rijen if _basis(r[productie]) and r[calculatie]}
    return {}


# ---------------- Uitbesteding ----------------
def uitbesteding_naam(omschrijving):
    """Inductie harden en inzetharden gaan naar een andere leverancier en krijgen elk een eigen tijd."""
    tekst = str(omschrijving or "").lower()
    if "verzink" in tekst:
        return "Verzinken"
    if "inzet" in tekst:
        return "Inzetharden"
    return "Inductie harden" if "hard" in tekst else ""


def uitbesteding_volgens_artikel(artikel):
    """Aan het eind van het artikelnummer: IH, CH (zie utils/uitbesteding.py) of EZ (verzinken)."""
    nummer = re.split(r"[_ ]", str(artikel or "").strip().upper())[0]
    harderij = harderij_volgens_artikel(nummer)
    if harderij:
        return harderij[0]
    return "Verzinken" if nummer.endswith("EZ") else ""


# ---------------- Eerdere orders ----------------
def _datum(waarde):
    iso = datum_naar_iso(waarde) or str(waarde or "")[:10]
    try:
        return dt.date.fromisoformat(iso)
    except ValueError:
        return None


def boekingen_per_calculatie(geproduceerd):
    """{calculatienummer: {plaats: {"uren", "eerste", "laatste"}}}"""
    uitkomst = {}
    for r in geproduceerd or []:
        nr, plaats = str(r.get("calculatienummer") or "").strip(), juiste_plaats(r.get("bewerkingsplaats") or "").upper()
        datum = _datum(r.get("datum"))
        try:
            uren = float(r.get("uren") or 0)
        except (TypeError, ValueError):
            continue
        if not nr or not plaats or datum is None or plaats in NIET_IN_APP:
            continue
        b = uitkomst.setdefault(nr, {}).setdefault(plaats, {"uren": 0.0, "eerste": datum, "laatste": datum})
        b["uren"] += uren
        b["eerste"], b["laatste"] = min(b["eerste"], datum), max(b["laatste"], datum)
    return uitkomst


def _soort(plaats):
    groep = groep_van(plaats)
    return groep if groep in SAMEN else plaats


def eerdere_orders(koppeling, historie, boekingen):
    """
    {artikel: [order]} van afgeronde orders met geboekte uren, nieuwste eerst. Elke order: productie,
    aantal, datum en ops {soort: {"plaats": {plaats: uren}, "uren", "eerste"}}.
    Orders die al in productie waren vóór de eerste geboekte week vallen af: daarvan ontbreken uren.
    """
    begin = min((b["eerste"] for ops in boekingen.values() for b in ops.values()), default=None)
    uitkomst = {}
    for o in historie or []:
        nr = _basis(o.get("productienummer"))
        ops, aantal = boekingen.get(str((koppeling or {}).get(nr) or "")), float(o.get("geproduceerd") or 0)
        start = _datum(o.get("inproductiedatum"))
        if not ops or aantal <= 0 or not o.get("geproduceerd_ja") or start is None or start < begin:
            continue
        per_soort = {}
        for plaats, b in ops.items():
            s = per_soort.setdefault(_soort(plaats), {"plaats": {}, "uren": 0.0, "eerste": b["eerste"]})
            s["plaats"][plaats] = b["uren"]
            s["uren"] += b["uren"]
            s["eerste"] = min(s["eerste"], b["eerste"])
        uitkomst.setdefault(str(o.get("artikelnummer") or "").strip(), []).append(
            {"productie": nr, "aantal": aantal, "datum": start, "ops": per_soort})
    for orders in uitkomst.values():
        orders.sort(key=lambda x: x["datum"], reverse=True)
    return uitkomst


def _plaats_van(soort, orders):
    """De machine van de nieuwste order; een reservemachine alleen als er geen andere gebruikt is."""
    plaatsen = [p for o in orders if soort in o["ops"]
                for p, _ in sorted(o["ops"][soort]["plaats"].items(), key=lambda x: -x[1])]
    return next((p for p in plaatsen if week_capa_van(p) and not PER_PLAATS[p].get("reserve")), plaatsen[0])


def _rang(soort):
    if soort == "G":
        return 99
    groep = soort if soort in SAMEN else groep_van(soort)
    return VOLGORDE.index(groep) if groep and groep in VOLGORDE else 50


def stappen_voor(artikel, aantal, orders, uitbesteed=()):
    """
    De stappen van een nieuwe order, uit de eerdere orders van hetzelfde artikel ([] = onbekend).
    - Een bewerking telt mee als minstens de helft van de eerdere orders hem had.
    - Uren: per stuk, de middelste van de AANTAL_ORDERS orders met het meest vergelijkbare aantal
      stuks, maal het nieuwe aantal (de insteltijd zit er dus verdeeld in).
    - Volgorde: de dag waarop de bewerking na de start van de order meestal begon.
    - Uitbesteding: na de laatste bewerking (bij alle gemeten orders was dat zo).
    """
    if not orders or not aantal:
        return []
    soorten = {s for o in orders for s in o["ops"]}
    soorten = [s for s in soorten if 2 * sum(s in o["ops"] for o in orders) >= len(orders)]

    def begin(soort):
        return statistics.median((o["ops"][soort]["eerste"] - min(x["eerste"] for x in o["ops"].values())).days
                                 for o in orders if soort in o["ops"])

    stappen = []
    for soort in sorted(soorten, key=lambda s: (begin(s), _rang(s), s)):
        gelijk = sorted((o for o in orders if soort in o["ops"]), key=lambda o: abs(math.log(o["aantal"] / aantal)))
        per_stuk = statistics.median(o["ops"][soort]["uren"] / o["aantal"] for o in gelijk[:AANTAL_ORDERS])
        stappen.append({"soort": "machine", "plaats": _plaats_van(soort, orders), "uren": round(per_stuk * aantal, 2)})
    namen = list(dict.fromkeys(n for n in uitbesteed if n))
    volgens_artikel = uitbesteding_volgens_artikel(artikel)
    if volgens_artikel and volgens_artikel not in namen:
        namen.append(volgens_artikel)
    # Eerst harden, dan verzinken
    return stappen + [{"soort": "uitbesteding", "bewerking": n} for n in sorted(namen, key=lambda n: n == "Verzinken")]


def dagen_uitbesteed(regels, koppeling, boekingen):
    """[(bewerking, laatste boeking vóór ontvangst, ontvangen)] voor elke helemaal ontvangen regel.
    'Datum ingevoerd' van de inkoop is niet bruikbaar: die ligt vaak vóór het maken van de order."""
    uitkomst = []
    for r in regels or []:
        naam, ontvangen = uitbesteding_naam(r.get("omschrijving")), _datum(r.get("ontvangen"))
        ops = boekingen.get(str((koppeling or {}).get(_basis(r.get("productienummer"))) or ""))
        if not naam or not ontvangen or not ops or r.get("open") is not False:
            continue
        ervoor = [b["laatste"] for b in ops.values() if b["laatste"] <= ontvangen]
        if ervoor:
            uitkomst.append((naam, max(ervoor), ontvangen))
    return uitkomst
