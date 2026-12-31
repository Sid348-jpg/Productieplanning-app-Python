"""
Rekenregels voor de pagina Gereedschap testen.

De rekenregels hangen af van de soort bewerking (zie rekenwijze()).
Veld 'diameter' = werkstukdiameter (draaien, afsteken, insteken), freesdiameter
(frezen) of boor/ruimer/draaddiameter. Spiebaansteken: veld 'toerental' = ingaand
toerental van de 2:1 houder. Vertanden: L hangt af van het product.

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


# Soort bewerking per bewerking (keuzelijst in het formulier)
SOORTEN = {
    "Draaien": ["Voordraaien", "Nadraaien", "Afsteken", "Insteken", "Draadsnijden",
                "Boren", "Tappen", "Ruimen", "Spiebaansteken"],
    "Frezen": ["Voorfrezen", "Nafrezen", "Boren", "Tappen", "Ruimen", "Draadfrezen"],
    "Vertanden": ["Schijffrezen", "Afwikkelen"],
}

# Spiebaansteken: slaglengte is altijd 32 mm; 2:1 houder = 2 slagen per omwenteling
SLAGLENGTE_SPIEBAAN = 32
# Vertanden: product bepaalt wat L is
VERTAND_PRODUCTEN = {
    "Tandwiel": "Productdikte L (mm)",
    "Worm": "Vertandlengte L (mm)",
    "Wormwiel": "Radiale inloopafstand L (mm)",
}

# Rekenwijze per (bewerking, soort). Zonder soort (oude tests): die van de bewerking.
_REKENWIJZE = {
    ("Draaien", None): "draaien", ("Draaien", "Voordraaien"): "draaien",
    ("Draaien", "Nadraaien"): "draaien", ("Draaien", "Afsteken"): "afsteken",
    ("Draaien", "Insteken"): "insteken", ("Draaien", "Draadsnijden"): "draadsnijden",
    ("Draaien", "Boren"): "boren", ("Draaien", "Tappen"): "tappen",
    ("Draaien", "Ruimen"): "ruimen", ("Draaien", "Spiebaansteken"): "spiebaan",
    ("Frezen", None): "frezen", ("Frezen", "Voorfrezen"): "frezen",
    ("Frezen", "Nafrezen"): "frezen", ("Frezen", "Boren"): "boren",
    ("Frezen", "Tappen"): "tappen", ("Frezen", "Ruimen"): "ruimen",
    ("Frezen", "Draadfrezen"): "draadfrezen",
    ("Vertanden", None): "vertanden", ("Vertanden", "Schijffrezen"): "vertanden",
    ("Vertanden", "Afwikkelen"): "vertanden",
}


def rekenwijze(test):
    """Welke rekenregels gelden voor deze test (zie Rules/tool-testing.md)."""
    bewerking = test.get("bewerking")
    soort = test.get("soort_bewerking") or None
    return _REKENWIJZE.get((bewerking, soort), _REKENWIJZE.get((bewerking, None), "geen"))


def _n(test):
    return toerental(test.get("vc"), test.get("diameter"))


def _vf(test):
    return voedingssnelheid_frezen(test.get("vc"), test.get("voeding_fz"),
                                   test.get("aantal_tanden"), test.get("diameter"))


def spiebaan_overzicht(test):
    """Spiebaansteken met 2:1 houder: slagen per minuut = ingaand toerental x 2.
    De voeding f (mm per omwenteling van de ingaande as) brengt de beitel op diepte.
    Tijd = max diepte / (f x toerental); aantal slagen = tijd x slagen per minuut;
    snedediepte per slag = max diepte / aantal slagen."""
    diepte = getal(test.get("snedediepte_ap"))
    n, f = getal(test.get("toerental")), getal(test.get("voeding_f"))
    uit = {"slaglengte": SLAGLENGTE_SPIEBAAN, "slagen_per_min": None, "tijd": None,
           "aantal_slagen": None, "diepte_per_slag": None}
    if _positief(n):
        uit["slagen_per_min"] = 2 * n
    if _positief(diepte, f, n):
        uit["tijd"] = diepte / (f * n) * 60
        uit["aantal_slagen"] = uit["tijd"] / 60 * uit["slagen_per_min"]
        uit["diepte_per_slag"] = diepte / uit["aantal_slagen"]
    return uit


def snedes(test):
    """De ingevulde snedes als lijst (lengte, ap, ae); alleen regels met lengte en ap.
    ae telt alleen bij frezen; zonder ae per snede geldt de ae van de test (oude tests)."""
    regels, ae_test = [], getal(test.get("snedebreedte_ae"))
    for snede in test.get("snedes") or []:
        lengte, ap = getal(snede.get("lengte")), getal(snede.get("ap"))
        if _positief(lengte, ap):
            ae = getal(snede.get("ae"))
            regels.append((lengte, ap, ae if _positief(ae) else ae_test))
    return regels


def snedes_overzicht(test):
    """Per snede: lengte, ap, ae (frezen), diameter, toerental en tijd (sec), plus totalen.
    Draaien: na elke snede wordt de diameter 2 x ap kleiner (buitendraaien,
    vc gelijk, dus het toerental stijgt). Frezen: vf is voor elke snede gelijk."""
    wijze = rekenwijze(test)
    regels, d = [], getal(test.get("diameter"))
    f = getal(test.get("voeding_f"))
    vf = _vf(test) if wijze == "frezen" else None
    for lengte, ap, ae in snedes(test):
        regel = {"lengte": lengte, "ap": ap, "ae": None, "diameter": None, "n": None, "tijd": None,
                 "volume": None}
        if wijze == "draaien":
            regel["diameter"] = d
            n = toerental(test.get("vc"), d) if _positief(d) else None
            regel["n"] = n
            if n is not None and _positief(f):
                regel["tijd"] = lengte / (f * n) * 60
            if _positief(d):
                regel["volume"] = math.pi * d * ap * lengte / 1000
                d = d - 2 * ap
        elif wijze == "frezen":
            regel["ae"] = ae
            if vf is not None:
                regel["tijd"] = lengte / vf * 60
            if _positief(ae):
                regel["volume"] = ap * ae * lengte / 1000
        regels.append(regel)
    return regels


def _som(regels, veld):
    waarden = [r[veld] for r in regels]
    return None if not waarden or None in waarden else sum(waarden)


def gebruikt_snedes(test):
    return rekenwijze(test) in ("draaien", "frezen") and bool(snedes(test))


def bewerkingstijd_sec(test):
    """Berekende tijd in het materiaal per stuk, in seconden."""
    if gebruikt_snedes(test):
        return _som(snedes_overzicht(test), "tijd")
    wijze = rekenwijze(test)
    n, f = _n(test), getal(test.get("voeding_f"))
    lengte = getal(test.get("snijlengte"))

    if wijze in ("draaien", "boren", "ruimen"):
        # Langs de lengte L met voeding f per omwenteling
        if n is None or not _positief(lengte, f):
            return None
        return lengte / (f * n) * 60
    if wijze == "insteken":
        # Radiaal tot de insteekdiepte (veld snedediepte_ap)
        diepte = getal(test.get("snedediepte_ap"))
        if n is None or not _positief(diepte, f):
            return None
        return diepte / (f * n) * 60
    if wijze == "afsteken":
        # Van de buitendiameter tot het midden: D/2, toerental op diameter D
        d = getal(test.get("diameter"))
        if n is None or not _positief(d, f):
            return None
        return (d / 2) / (f * n) * 60
    if wijze in ("draadsnijden", "tappen"):
        spoed = getal(test.get("spoed"))
        if n is None or not _positief(lengte, spoed):
            return None
        tijd = lengte / (spoed * n) * 60
        if wijze == "tappen":
            return tijd * 2  # erin en eruit met dezelfde snelheid
        snedes = getal(test.get("aantal_snedes"))
        return tijd * snedes if _positief(snedes) else None
    if wijze == "spiebaan":
        return spiebaan_overzicht(test)["tijd"]
    if wijze in ("frezen", "draadfrezen", "vertanden"):
        vf = _vf(test)
        if vf is None or not _positief(lengte):
            return None
        return lengte / vf * 60
    return None


def spaanvolume_q(test):
    """Spaanvolume Q in cm3/min. Met snedes: totaal volume / totale tijd."""
    if gebruikt_snedes(test):
        regels = snedes_overzicht(test)
        volume, tijd = _som(regels, "volume"), _som(regels, "tijd")
        return volume / (tijd / 60) if volume is not None and _positief(tijd) else None
    wijze = rekenwijze(test)
    vc, f = getal(test.get("vc")), getal(test.get("voeding_f"))
    ap, ae = getal(test.get("snedediepte_ap")), getal(test.get("snedebreedte_ae"))

    if wijze == "draaien":
        return vc * f * ap if _positief(vc, f, ap) else None
    if wijze in ("insteken", "afsteken"):
        # Steekbreedte (veld snedebreedte_ae) in plaats van snedediepte
        return vc * f * ae if _positief(vc, f, ae) else None
    if wijze == "boren":
        d = getal(test.get("diameter"))
        return d * f * vc / 4 if _positief(d, f, vc) else None
    if wijze == "frezen":
        vf = _vf(test)
        if vf is None or not _positief(ap, ae):
            return None
        return ap * ae * vf / 1000
    return None


def volume_per_stuk(test):
    """Volume per stuk in cm3. Handmatig ingevuld gaat voor berekend."""
    handmatig = getal(test.get("volume_per_stuk"))
    if _positief(handmatig):
        return handmatig
    if gebruikt_snedes(test):
        return _som(snedes_overzicht(test), "volume")

    wijze = rekenwijze(test)
    ap = getal(test.get("snedediepte_ap"))
    lengte = getal(test.get("snijlengte"))

    if wijze == "draaien":
        d = getal(test.get("diameter"))
        if not _positief(d, ap, lengte):
            return None
        return math.pi * d * ap * lengte / 1000

    if wijze == "frezen":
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


def platen_per_stuk(test):
    """Kosten van het snijgereedschap per stuk in euro: prijs / snijkanten / stuks.
    Frezen: prijs x aantal wisselplaten (leeg = 1), want alle platen slijten tegelijk."""
    prijs = getal(test.get("prijs"))
    snijkanten = getal(test.get("aantal_snijkanten")) or 1
    stuks = stuks_per_snijkant(test)
    if not _positief(prijs) or stuks is None:
        return None
    platen = getal(test.get("aantal_wisselplaten")) if test.get("bewerking") == "Frezen" else None
    return prijs * (platen if _positief(platen) else 1) / snijkanten / stuks


def body_per_stuk(test):
    """Kosten van de freesbody per stuk in euro: prijs body / levensduur in stuks.
    None als het geen frezen is of als prijs of levensduur ontbreekt."""
    prijs, levensduur = getal(test.get("prijs_freesbody")), getal(test.get("levensduur_freesbody"))
    if test.get("bewerking") != "Frezen" or not _positief(prijs, levensduur):
        return None
    return prijs / levensduur


def kosten_per_stuk(test):
    """Gereedschapskosten per stuk in euro: snijgereedschap + freesbody (als die is ingevuld)."""
    platen = platen_per_stuk(test)
    return None if platen is None else platen + (body_per_stuk(test) or 0)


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