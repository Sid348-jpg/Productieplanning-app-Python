"""
Gereedschapskosten: berekening (zonder Streamlit, zodat het te testen is).

Boekingen: {"ordernummer", "code", "aantal", "bewerkingsplaats", "machine", "nageslepen", ...};
prijzen: {code: nieuwprijs per stuk, prijs_sleutel(code, True): prijs na naslijpen}.
Een gereedschap zonder prijs telt niet mee in de kosten, maar wordt wel gemeld.
"""

from data.bewerkingsplaatsen import GROEP_NAMEN, groep_van

ONBEKEND = "Onbekend"
INDELINGEN = ["Order", "Bewerking", "Machine", "Machinegroep", "Soort gereedschap"]


def prijs_sleutel(code, nageslepen=False):
    """Sleutel in de prijzen: de code (nieuw) of 'code · nageslepen'."""
    return f"{code} · nageslepen" if nageslepen else str(code)


def _prijs(waarde):
    """Prijs als getal; None (geen prijs) bij leeg of 0 of minder."""
    try:
        prijs = float(waarde)
    except (TypeError, ValueError):
        return None
    return prijs if prijs > 0 else None


def prijzen_van(rijen):
    """
    [{"code": "X", "prijs": 12.5, "prijs_nageslepen": 8}] ->
    {"X": 12.5, "X · nageslepen": 8}. Een prijs van 0 telt als geen prijs.
    """
    uit = {}
    for r in rijen or []:
        if "code" not in r:
            continue
        for nageslepen, kolom in ((False, "prijs"), (True, "prijs_nageslepen")):
            prijs = _prijs(r.get(kolom))
            if prijs is not None:
                uit[prijs_sleutel(r["code"], nageslepen)] = prijs
    return uit


def prijs_van_boeking(boeking, prijzen):
    """Prijs per stuk van een boeking: nieuw- of naslijpprijs; None als die er niet is."""
    return prijzen.get(prijs_sleutel(boeking.get("code"), bool(boeking.get("nageslepen"))))


def _tekst(waarde):
    return str(waarde or "").strip()


def groep_tekst(boeking):
    """'A - Draaien' voor de machinegroep van een boeking, of 'Onbekend'."""
    plaats = _tekst(boeking.get("bewerkingsplaats")) or _tekst(boeking.get("machine"))
    letter = groep_van(plaats) if plaats else ""
    return f"{letter} - {GROEP_NAMEN[letter]}" if letter in GROEP_NAMEN else ONBEKEND


def sleutel_van(boeking, indeling, soorten=None):
    """Naam waaronder deze boeking telt, voor een indeling uit INDELINGEN."""
    order = _tekst(boeking.get("ordernummer"))
    if indeling == "Order":
        return order
    if indeling == "Bewerking":
        plaats = _tekst(boeking.get("bewerkingsplaats"))
        return f"{order} · {plaats}" if plaats else f"{order} · {ONBEKEND}"
    if indeling == "Machine":
        return _tekst(boeking.get("machine")) or ONBEKEND
    if indeling == "Machinegroep":
        return groep_tekst(boeking)
    if indeling == "Soort gereedschap":
        return _tekst((soorten or {}).get(_tekst(boeking.get("code")))) or ONBEKEND
    raise ValueError(indeling)


def kosten_per(boekingen, prijzen, indeling="Order", soorten=None):
    """
    Per sleutel (order, bewerking, machine, machinegroep of soort gereedschap; soorten = {code: soort}):
    {"kosten", "stuks" (aantal geboekt; bij wisselplaten het aantal platen),
    "snijkanten" (gebruikt), "boekingen", "zonder_prijs" (codes)}.
    """
    uit = {}
    for b in boekingen or []:
        if not _tekst(b.get("ordernummer")):
            continue
        regel = uit.setdefault(
            sleutel_van(b, indeling, soorten),
            {"kosten": 0.0, "stuks": 0.0, "snijkanten": 0, "boekingen": 0, "zonder_prijs": set()},
        )
        aantal = float(b.get("aantal") or 0)
        regel["stuks"] += aantal
        regel["boekingen"] += 1
        regel["snijkanten"] += int(b.get("snijkanten_gebruikt") or 0)
        prijs = prijs_van_boeking(b, prijzen)
        if prijs is None:
            regel["zonder_prijs"].add(prijs_sleutel(b.get("code"), bool(b.get("nageslepen"))))
        else:
            regel["kosten"] += aantal * prijs
    return uit


def kosten_per_order(boekingen, prijzen):
    return kosten_per(boekingen, prijzen, "Order")


def kosten_per_stuk(kosten, gereed):
    """Gereedschapskosten per gemaakt product; None als er nog niets gereed is."""
    if not gereed or gereed <= 0:
        return None
    return kosten / gereed


def heeft_boekingen(boekingen, ordernummer):
    """True als er op deze order al gereedschap is geboekt."""
    order = _tekst(ordernummer)
    return any(_tekst(b.get("ordernummer")) == order for b in boekingen or [])


def orders_zonder_boekingen(runs, boekingen):
    """
    ‼️ Orders die gestart zijn (regels uit order_starts) maar waar geen gereedschap op
    is geboekt. Alleen starts vanaf de eerste boeking, want eerder bestond boeken niet.
    Geeft [{"order", "artikel", "machines", "laatste_start"}], nieuwste eerst.
    """
    data = [str(b.get("geboekt_op") or "") for b in boekingen or [] if b.get("geboekt_op")]
    if not data:
        return []
    sinds = min(data)
    geboekt = {_tekst(b.get("ordernummer")) for b in boekingen}
    per_order = {}
    for r in runs or []:
        order = _tekst(r.get("productieordernr"))
        start = str(r.get("gestart_op") or "")
        if not order or order in geboekt or not start or start < sinds:
            continue
        regel = per_order.setdefault(
            order, {"order": order, "artikel": _tekst(r.get("artikelnummer")),
                    "machines": set(), "laatste_start": ""},
        )
        regel["machines"].add(_tekst(r.get("machine")))
        regel["laatste_start"] = max(regel["laatste_start"], start)
    uit = [dict(r, machines=", ".join(sorted(m for m in r["machines"] if m)))
           for r in per_order.values()]
    return sorted(uit, key=lambda r: r["laatste_start"], reverse=True)
