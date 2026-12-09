"""
Gereedschapskosten per order, berekend uit de benchmarks (zonder Streamlit, zodat het te testen is).

De operator boekt niets meer. Open orders én afgeronde orders (orderhistorie) tellen mee. Per artikelnummer tellen we de "kosten per stuk" van alle
benchmark-tests (Gereedschap test) van dat artikel op, bijvoorbeeld voordraaien + frezen.
Kosten van een order = die kosten per stuk x het aantal gemaakte stuks (Gereed).
Een benchmark zonder kosten per stuk (prijs of standtijd ontbreekt) telt niet mee, maar
wordt wel gemeld.
"""

import re

from data.bewerkingsplaatsen import GROEP_NAMEN, groep_van
from utils.gereedschap_berekening import kosten_per_stuk as test_kosten_per_stuk
from utils.gereedschap_keuzes import GROEP_PER_BEWERKING

ONBEKEND = "Onbekend"
INDELINGEN = ["Artikel", "Bewerking", "Machine", "Machinegroep"]


def _tekst(waarde):
    return str(waarde or "").strip()


def artikel_sleutel(artikelnummer):
    """Artikelnummers vergelijken zonder spaties en hoofdletters."""
    return _tekst(artikelnummer).upper()


OPEN, AFGEROND = "Open", "Afgerond"


def alle_orders(open_orders, afgeronde):
    """
    Open orders (gegevens "orders") en afgeronde orders (orderhistorie) in één lijst.
    Een afgeronde order krijgt "gereed" = geproduceerd en "gereed_op" = Productie gereed.
    Staat een order in beide, dan telt de open order.
    """
    uit = [dict(o, status_kosten=OPEN) for o in open_orders or []]
    open_nummers = {_tekst(o.get("ordernummer")) for o in uit}
    for r in afgeronde or []:
        nummer = _tekst(r.get("productienummer"))
        if nummer and nummer not in open_nummers:
            uit.append({"ordernummer": nummer, "artikelnummer": r.get("artikelnummer"),
                        "omschrijving": r.get("omschrijving"), "gereed": r.get("geproduceerd"),
                        "gereed_op": _tekst(r.get("productie_gereed"))[:10], "status_kosten": AFGEROND})
    return uit


def gereed_van(order):
    """Aantal gemaakte stuks: "gereed" (afgeronde order) of uit de productiestatus
    ('5 van 20 gereed'); None als het onbekend is."""
    if order.get("gereed") is not None:
        try:
            return float(order["gereed"])
        except (TypeError, ValueError):
            return None
    gevonden = re.search(r"(\d+(?:[.,]\d+)?)\s*van", _tekst(order.get("productiestatus")))
    if not gevonden:
        return None
    return float(gevonden.group(1).replace(",", "."))


def bewerking_tekst(test):
    """'Draaien · Voordraaien', of alleen de bewerking als de soort ontbreekt."""
    delen = [_tekst(test.get("bewerking")), _tekst(test.get("soort_bewerking"))]
    return " · ".join(d for d in delen if d) or ONBEKEND


def groep_tekst(test):
    """'A - Draaien' voor de machinegroep van een benchmark, of 'Onbekend'."""
    machine = _tekst(test.get("bewerkingsplaats"))
    letter = (groep_van(machine) if machine else "") or GROEP_PER_BEWERKING.get(_tekst(test.get("bewerking")), "")
    return f"{letter} - {GROEP_NAMEN[letter]}" if letter in GROEP_NAMEN else ONBEKEND


# Oude tests zonder soort bewerking rekenen als voordraaien / voorfrezen
STANDAARD_SOORT = {"Draaien": "Voordraaien", "Frezen": "Voorfrezen"}


def benchmark_sleutel(test):
    """(artikel, bewerking, soort): per sleutel mag er maar één benchmark zijn.
    None als de test geen artikelnummer heeft."""
    artikel = artikel_sleutel(test.get("artikelnummer"))
    if not artikel:
        return None
    bewerking = _tekst(test.get("bewerking"))
    soort = _tekst(test.get("soort_bewerking")) or STANDAARD_SOORT.get(bewerking, "")
    return (artikel, bewerking, soort)


def andere_benchmarks(tests, test):
    """De andere benchmarks met hetzelfde artikel, dezelfde bewerking en soort als deze test."""
    sleutel = benchmark_sleutel(test)
    if sleutel is None:
        return []
    return [t for t in tests or [] if t.get("is_benchmark")
            and str(t.get("id")) != str(test.get("id")) and benchmark_sleutel(t) == sleutel]


def _nieuwste_eerst(test):
    return (str(test.get("datum") or ""), str(test.get("aangemaakt") or ""))


def benchmarks_per_artikel(tests):
    """
    {artikel_sleutel: [benchmark-tests van dat artikel]}; tests zonder artikel tellen niet.
    Per soort bewerking telt er maar één: staan er (uit vroeger) toch twee, dan de nieuwste.
    """
    per_sleutel = {}
    for t in sorted((t for t in tests or [] if t.get("is_benchmark")), key=_nieuwste_eerst, reverse=True):
        sleutel = benchmark_sleutel(t)
        if sleutel is not None and sleutel not in per_sleutel:
            per_sleutel[sleutel] = t
    uit = {}
    for (artikel, _b, _s), t in per_sleutel.items():
        uit.setdefault(artikel, []).append(t)
    return uit


def kosten_per_order(orders, tests):
    """
    Per order: {"order", "status" (Open/Afgerond), "gereed_op", "artikel", "omschrijving", "gereed", "benchmarks" (aantal),
    "per_stuk" (som van de benchmarks, None zonder bruikbare benchmark), "kosten"
    (per_stuk x gereed, None als dat niet kan), "onvolledig" (benchmarks zonder kosten per stuk)}.
    """
    per_artikel = benchmarks_per_artikel(tests)
    uit = []
    for o in orders or []:
        nummer = _tekst(o.get("ordernummer"))
        if not nummer:
            continue
        bms = per_artikel.get(artikel_sleutel(o.get("artikelnummer")), [])
        bedragen = [test_kosten_per_stuk(t) for t in bms]
        bekend = [b for b in bedragen if b is not None]
        per_stuk = sum(bekend) if bekend else None
        gereed = gereed_van(o)
        uit.append({
            "order": nummer,
            "status": o.get("status_kosten") or OPEN,
            "gereed_op": _tekst(o.get("gereed_op")),
            "artikel": _tekst(o.get("artikelnummer")),
            "omschrijving": _tekst(o.get("omschrijving")),
            "gereed": gereed,
            "benchmarks": len(bms),
            "per_stuk": per_stuk,
            "kosten": per_stuk * gereed if per_stuk is not None and gereed is not None else None,
            "onvolledig": [bewerking_tekst(t) for t, b in zip(bms, bedragen) if b is None],
        })
    return uit


def sleutel_van(test, indeling, artikel=""):
    """Naam waaronder een benchmark telt, voor een indeling uit INDELINGEN."""
    if indeling == "Artikel":
        return artikel or ONBEKEND
    if indeling == "Bewerking":
        return bewerking_tekst(test)
    if indeling == "Machine":
        return _tekst(test.get("bewerkingsplaats")) or ONBEKEND
    if indeling == "Machinegroep":
        return groep_tekst(test)
    raise ValueError(indeling)


def kosten_per(orders, tests, indeling):
    """
    Kosten van alle orders verdeeld per artikel, bewerking, machine of machinegroep:
    {naam: {"kosten", "stuks" (gemaakte stuks), "orders" (aantal)}}.
    Per order en benchmark: kosten per stuk van die benchmark x gereed.
    """
    per_artikel = benchmarks_per_artikel(tests)
    uit = {}
    for o in orders or []:
        gereed = gereed_van(o)
        if not _tekst(o.get("ordernummer")) or not gereed:
            continue
        artikel = _tekst(o.get("artikelnummer"))
        gezien = set()
        for t in per_artikel.get(artikel_sleutel(artikel), []):
            bedrag = test_kosten_per_stuk(t)
            if bedrag is None:
                continue
            naam = sleutel_van(t, indeling, artikel)
            regel = uit.setdefault(naam, {"kosten": 0.0, "stuks": 0.0, "orders": 0})
            regel["kosten"] += bedrag * gereed
            if naam not in gezien:  # een order telt één keer per naam
                regel["stuks"] += gereed
                regel["orders"] += 1
                gezien.add(naam)
    return uit
