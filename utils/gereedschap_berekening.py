"""
Rekenregels voor de pagina Gereedschap testen.

Draaien : veld 'diameter' = werkstukdiameter (mm)
Frezen  : veld 'diameter' = freesdiameter (mm)
Vertanden: tijd en Q niet te berekenen, alleen volume per stuk (handmatig)

Alle velden zijn optioneel. Ontbreekt er iets, dan geeft een functie None terug.
"""

import math


def getal(waarde):
    """Zet een waarde om naar een getal. Leeg of ongeldig wordt None."""
    if waarde is None or waarde == "":
        return None
    try:
        if isinstance(waarde, str):
            waarde = waarde.replace(",", ".")
        return float(waarde)
    except (ValueError, TypeError):
        return None


def _positief(*waarden):
    """True als alle waarden een getal groter dan 0 zijn."""
    return all(w is not None and w > 0 for w in waarden)


def toerental(vc, diameter):
    """Toerental n in omw/min: n = vc x 1000 / (pi x D)."""
    vc, diameter = getal(vc), getal(diameter)
    if not _positief(vc, diameter):
        return None
    return vc * 1000 / (math.pi * diameter)


def voedingssnelheid_frezen(vc, voeding_fz, aantal_tanden, diameter):
    """Voedingssnelheid vf in mm/min: vf = fz x z x n."""
    n = toerental(vc, diameter)
    fz, z = getal(voeding_fz), getal(aantal_tanden)
    if n is None or not _positief(fz, z):
        return None
    return fz * z * n


def bewerkingstijd_sec(test):
    """Berekende tijd in het materiaal per stuk, in seconden."""
    bewerking = test.get("bewerking")
    lengte = getal(test.get("snijlengte"))
    if not _positief(lengte):
        return None

    if bewerking == "Draaien":
        n = toerental(test.get("vc"), test.get("diameter"))
        f = getal(test.get("voeding_f"))
        if n is None or not _positief(f):
            return None
        return lengte / (f * n) * 60

    if bewerking == "Frezen":
        vf = voedingssnelheid_frezen(
            test.get("vc"), test.get("voeding_fz"),
            test.get("aantal_tanden"), test.get("diameter"),
        )
        if vf is None:
            return None
        return lengte / vf * 60

    return None


def spaanvolume_q(test):
    """Spaanvolume Q in cm3/min."""
    bewerking = test.get("bewerking")
    ap = getal(test.get("snedediepte_ap"))

    if bewerking == "Draaien":
        vc, f = getal(test.get("vc")), getal(test.get("voeding_f"))
        if not _positief(vc, f, ap):
            return None
        return vc * f * ap

    if bewerking == "Frezen":
        ae = getal(test.get("snedebreedte_ae"))
        vf = voedingssnelheid_frezen(
            test.get("vc"), test.get("voeding_fz"),
            test.get("aantal_tanden"), test.get("diameter"),
        )
        if vf is None or not _positief(ap, ae):
            return None
        return ap * ae * vf / 1000

    return None


def volume_per_stuk(test):
    """Volume per stuk in cm3. Handmatig ingevuld gaat voor berekend."""
    handmatig = getal(test.get("volume_per_stuk"))
    if _positief(handmatig):
        return handmatig

    bewerking = test.get("bewerking")
    ap = getal(test.get("snedediepte_ap"))
    lengte = getal(test.get("snijlengte"))

    if bewerking == "Draaien":
        d = getal(test.get("diameter"))
        if not _positief(d, ap, lengte):
            return None
        return math.pi * d * ap * lengte / 1000

    if bewerking == "Frezen":
        ae = getal(test.get("snedebreedte_ae"))
        if not _positief(ap, ae, lengte):
            return None
        return ap * ae * lengte / 1000

    return None


def stuks_per_snijkant(test):
    """Standtijd omgerekend naar stuks per snijkant."""
    standtijd = getal(test.get("standtijd"))
    if not _positief(standtijd):
        return None
    if test.get("standtijd_eenheid", "stuks") == "stuks":
        return standtijd
    tijd = bewerkingstijd_sec(test) or getal(test.get("cyclustijd_sec"))
    if not _positief(tijd):
        return None
    return standtijd * 60 / tijd


def totaal_volume(test):
    """Totaal verspaand volume per snijkant in cm3."""
    standtijd = getal(test.get("standtijd"))
    if not _positief(standtijd):
        return None
    if test.get("standtijd_eenheid", "stuks") == "minuten":
        q = spaanvolume_q(test)
        if q is not None:
            return q * standtijd
    stuks = stuks_per_snijkant(test)
    vps = volume_per_stuk(test)
    if stuks is None or vps is None:
        return None
    return stuks * vps


def kosten_per_stuk(test):
    """Gereedschapskosten per stuk in euro: prijs / snijkanten / stuks."""
    prijs = getal(test.get("prijs"))
    snijkanten = getal(test.get("aantal_snijkanten")) or 1
    stuks = stuks_per_snijkant(test)
    if not _positief(prijs) or stuks is None:
        return None
    return prijs / snijkanten / stuks


def kosten_per_serie(test):
    """Gereedschapskosten per serie in euro: kosten per stuk x seriegrootte."""
    per_stuk = kosten_per_stuk(test)
    serie = getal(test.get("seriegrootte"))
    if per_stuk is None or not _positief(serie):
        return None
    return per_stuk * serie


def verschil_per_serie(test, benchmark):
    """Verschil in euro per serie met de benchmark, bij de seriegrootte van deze
    test (- is goedkoper dan de benchmark)."""
    per_stuk, bm_per_stuk = kosten_per_stuk(test), kosten_per_stuk(benchmark or {})
    serie = getal(test.get("seriegrootte"))
    if per_stuk is None or bm_per_stuk is None or not _positief(serie):
        return None
    return (per_stuk - bm_per_stuk) * serie


def verschil_procent(waarde, benchmark):
    """Verschil met de benchmark in procent (+ is hoger dan benchmark)."""
    waarde, benchmark = getal(waarde), getal(benchmark)
    if waarde is None or not _positief(benchmark):
        return None
    return (waarde - benchmark) / benchmark * 100


# Score t.o.v. de benchmark: (kolomnaam, rekenfunctie, hoger is beter)
SCORE_KOLOMMEN = [
    ("Standtijd", stuks_per_snijkant, True),
    ("Kosten/stuk", kosten_per_stuk, False),
    ("Tijd", bewerkingstijd_sec, False),
    ("Q", spaanvolume_q, True),
]


def score(test, benchmark):
    """Verschil met de benchmark in % per kolom (None als het niet te berekenen is)."""
    if not benchmark:
        return {naam: None for naam, _, _ in SCORE_KOLOMMEN}
    return {
        naam: verschil_procent(functie(test), functie(benchmark))
        for naam, functie, _ in SCORE_KOLOMMEN
    }


def is_beter(kolom, pct):
    """True als dit verschil beter is dan de benchmark, False als slechter, None bij 0/onbekend."""
    if pct is None or round(pct) == 0:
        return None
    hoger_beter = next(h for naam, _, h in SCORE_KOLOMMEN if naam == kolom)
    return (pct > 0) == hoger_beter


if __name__ == "__main__":
    draaien = {
        "bewerking": "Draaien", "vc": 220, "voeding_f": 0.25,
        "snedediepte_ap": 2, "diameter": 60, "snijlengte": 100,
        "standtijd": 120, "prijs": 12, "aantal_snijkanten": 4,
    }
    frezen = {
        "bewerking": "Frezen", "vc": 180, "voeding_fz": 0.1,
        "aantal_tanden": 4, "diameter": 16, "snedediepte_ap": 3,
        "snedebreedte_ae": 8, "snijlengte": 200,
        "standtijd": 300, "prijs": 85,
    }
    for naam, t in [("Draaien", draaien), ("Frezen", frezen)]:
        print(f"--- {naam} ---")
        print(f"Bewerkingstijd : {bewerkingstijd_sec(t):.1f} sec")
        print(f"Spaanvolume Q  : {spaanvolume_q(t):.1f} cm3/min")
        print(f"Volume per stuk: {volume_per_stuk(t):.1f} cm3")
        print(f"Totaal volume  : {totaal_volume(t):.0f} cm3")
        print(f"Kosten per stuk: EUR {kosten_per_stuk(t):.3f}")