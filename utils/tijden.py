"""
Controle van insteltijd en cyclustijd: werkelijk (ingevuld bij afkeur/gereedmelden)
tegenover gepland (uit de Bemet-weekbezetting).

Eenheden (nooit door elkaar):
- insteltijd altijd in minuten
- cyclustijd altijd in seconden per stuk
In de weekbezetting staan beide in minuten; de cyclustijd wordt hier omgerekend.
"""

import statistics

import pandas as pd

from data.bewerkingsplaatsen import juiste_plaats
from utils.status import _sleutel

# Grenzen voor de kleur van het verschil (werkelijk t.o.v. gepland, in %).
# Sneller dan gepland of tot GRENS_GROEN% langzamer = groen,
# tot GRENS_ORANJE% langzamer = oranje, daarboven rood.
GRENS_GROEN = 5
GRENS_ORANJE = 20

# Signaal "Bemet aanpassen" (per artikelnummer en werkplek, want elke werkplek is een eigen
# bewerking; apart voor insteltijd en cyclustijd).
# Telt beide kanten: langzamer én sneller dan gepland.
# - de laatste BEMET_OP_RIJ registraties wijken elk meer dan BEMET_GRENS_OP_RIJ% af, of
# - de laatste registratie wijkt meer dan BEMET_GRENS_DIRECT% af.
BEMET_GRENS_OP_RIJ = 10
BEMET_OP_RIJ = 2
BEMET_GRENS_DIRECT = 25
# Advies voor de nieuwe tijd: de middelste (mediaan) van de laatste ADVIES_AANTAL
# werkelijke tijden; zijn er minder, dan van wat er is.
ADVIES_AANTAL = 3
SOORTEN = ("instel", "cyclus")


def _getal(waarde):
    """Getal of None (leeg, tekst of 0 telt als niet ingevuld)."""
    try:
        getal = float(waarde)
    except (TypeError, ValueError):
        return None
    if pd.isna(getal) or getal <= 0:
        return None
    return getal


def geplande_tijden(weekbezetting):
    """
    Geplande tijden per bewerking uit de weekbezetting:
    (productieordernr, bewerkingsplaats) -> (insteltijd in minuten, cyclustijd in seconden).
    Een bewerking staat soms in meer weken; de eerste ingevulde waarde telt.
    """
    uitkomst = {}
    for rij in weekbezetting or []:
        sleutel = _sleutel(rij.get("productienummer"), rij.get("plaats"))
        if not sleutel[0]:
            continue
        instel = _getal(rij.get("insteltijd"))
        cyclus_min = _getal(rij.get("cyclustijd"))
        cyclus = cyclus_min * 60 if cyclus_min is not None else None
        oud_instel, oud_cyclus = uitkomst.get(sleutel, (None, None))
        uitkomst[sleutel] = (
            oud_instel if oud_instel is not None else instel,
            oud_cyclus if oud_cyclus is not None else cyclus,
        )
    return uitkomst


def gepland_voor(geplande, order, plaats):
    """(geplande insteltijd in minuten, geplande cyclustijd in seconden) of (None, None)."""
    return geplande.get(_sleutel(order, plaats), (None, None))


def verschil_procent(werkelijk, gepland):
    """Hoeveel % de werkelijke tijd boven (+) of onder (-) de geplande ligt."""
    if werkelijk is None or gepland is None or gepland <= 0:
        return None
    return (werkelijk - gepland) / gepland * 100


def kleur_verschil(procent):
    """'groen', 'oranje', 'rood' of None (niets te vergelijken)."""
    if procent is None:
        return None
    if procent <= GRENS_GROEN:
        return "groen"
    if procent <= GRENS_ORANJE:
        return "oranje"
    return "rood"


def tijden_regels(registraties, geplande):
    """
    Eén regel per registratie met ingevulde insteltijd of cyclustijd.
    Gepland: eerst wat bij het gereedmelden is bewaard, anders uit de huidige weekbezetting.
    """
    regels = []
    for r in registraties:
        instel = _getal(r.get("insteltijd_min"))
        cyclus = _getal(r.get("cyclustijd_sec"))
        if instel is None and cyclus is None:
            continue
        plan_instel = _getal(r.get("geplande_insteltijd_min"))
        plan_cyclus = _getal(r.get("geplande_cyclustijd_sec"))
        if plan_instel is None or plan_cyclus is None:
            uit_import = gepland_voor(geplande, r.get("productieordernr"), r.get("bewerkingsplaats"))
            plan_instel = plan_instel if plan_instel is not None else uit_import[0]
            plan_cyclus = plan_cyclus if plan_cyclus is not None else uit_import[1]
        regels.append(
            {
                # Oudere registraties (van vóór het veld insteller) hebben geen insteller
                "insteller": str(r.get("insteller") or "").strip() or "Onbekend",
                "operator": str(r.get("operator") or "").strip() or "Onbekend",
                "artikelnummer": str(r.get("artikelnummer") or "").strip(),
                "productieordernr": _sleutel(r.get("productieordernr"), "")[0],
                "machine": str(r.get("machine") or "").strip(),
                "bewerkingsplaats": juiste_plaats(r.get("bewerkingsplaats") or r.get("machine") or ""),
                "datum": r.get("aangemaakt_op"),
                "instel": instel,
                "plan_instel": plan_instel,
                "cyclus": cyclus,
                "plan_cyclus": plan_cyclus,
            }
        )
    return regels


def _gemiddelde(waarden):
    waarden = [w for w in waarden if w is not None]
    return sum(waarden) / len(waarden) if waarden else None


def overzicht(regels):
    """
    Per insteller en artikelnummer: aantal registraties, gemiddelde werkelijke en
    geplande insteltijd en cyclustijd, en het verschil in %.
    De operators (wie de afkeur invulde) staan er ter info bij.
    Het verschil wordt alleen berekend over registraties waar beide bekend zijn.
    """
    groepen = {}
    for regel in regels:
        groepen.setdefault((regel["insteller"], regel["artikelnummer"]), []).append(regel)

    uitkomst = []
    for (insteller, artikel), lijst in groepen.items():
        rij = {
            "insteller": insteller,
            "artikelnummer": artikel,
            "operators": sorted({r["operator"] for r in lijst}, key=str.lower),
            "aantal": len(lijst),
        }
        for soort in ("instel", "cyclus"):
            werkelijk = _gemiddelde([r[soort] for r in lijst])
            gepland = _gemiddelde([r[f"plan_{soort}"] for r in lijst])
            # Verschil alleen over paren waar beide bekend zijn
            paren = [r for r in lijst if r[soort] is not None and r[f"plan_{soort}"] is not None]
            verschil = verschil_procent(
                _gemiddelde([r[soort] for r in paren]),
                _gemiddelde([r[f"plan_{soort}"] for r in paren]),
            )
            rij[soort] = werkelijk
            rij[f"plan_{soort}"] = gepland
            rij[f"verschil_{soort}"] = verschil
        uitkomst.append(rij)
    return sorted(uitkomst, key=lambda r: (r["insteller"].lower(), r["artikelnummer"]))


def _tijdstip(waarde):
    """Datum als tijdstip (UTC) om op te sorteren; onleesbaar = heel oud."""
    try:
        tijd = pd.to_datetime(waarde, utc=True)
    except (TypeError, ValueError):
        tijd = None
    return pd.Timestamp.min.tz_localize("UTC") if tijd is None or pd.isna(tijd) else tijd


def nieuw_naar_oud(regels):
    return sorted(regels, key=lambda r: _tijdstip(r["datum"]), reverse=True)


def bemet_signaal(regels_artikel, soort, aangepast_op=None):
    """
    Moet de insteltijd ('instel') of cyclustijd ('cyclus') van dit artikel in Bemet
    aangepast worden? Alleen registraties met werkelijk én gepland tellen, en alleen
    die van na de laatste keer 'Aangepast in Bemet' (aangepast_op).
    Geeft None of {gepland, advies, verschil (laatste keer, %), aantal}.
    """
    grens = _tijdstip(aangepast_op) if aangepast_op else None
    paren = [
        r for r in nieuw_naar_oud(regels_artikel)
        if r[soort] is not None and r[f"plan_{soort}"] is not None
        and (grens is None or _tijdstip(r["datum"]) > grens)
    ]
    if not paren:
        return None
    verschillen = [abs(verschil_procent(r[soort], r[f"plan_{soort}"])) for r in paren]
    direct = verschillen[0] > BEMET_GRENS_DIRECT
    op_rij = len(verschillen) >= BEMET_OP_RIJ and all(
        v > BEMET_GRENS_OP_RIJ for v in verschillen[:BEMET_OP_RIJ]
    )
    if not (direct or op_rij):
        return None
    laatste = paren[0]
    return {
        "gepland": laatste[f"plan_{soort}"],
        "advies": statistics.median(r[soort] for r in paren[:ADVIES_AANTAL]),
        "verschil": verschil_procent(laatste[soort], laatste[f"plan_{soort}"]),
        "aantal": min(len(paren), ADVIES_AANTAL),
    }


def bewerking(regel):
    """(artikelnummer, werkplek): elke werkplek van een artikel is een eigen bewerking."""
    return regel["artikelnummer"], regel.get("bewerkingsplaats") or ""


def laatste_aanpassingen(aanpassingen):
    """
    (artikelnummer, werkplek, soort) -> tijdstip van de laatste keer 'Aangepast in Bemet'.
    Werkplek "" (vastgelegd vóór de kolom bewerkingsplaats) geldt voor alle werkplekken.
    """
    uitkomst = {}
    for a in aanpassingen or []:
        plek = juiste_plaats(a.get("bewerkingsplaats") or "")
        sleutel = (str(a.get("artikelnummer") or "").strip(), plek, a.get("soort"))
        if not sleutel[0] or a.get("aangepast_op") is None:
            continue
        if sleutel not in uitkomst or _tijdstip(a["aangepast_op"]) > _tijdstip(uitkomst[sleutel]):
            uitkomst[sleutel] = a["aangepast_op"]
    return uitkomst


def signalen_per_artikel(regels, aanpassingen=None):
    """(artikelnummer, werkplek) -> {soort: signaal}, alleen bewerkingen met een open signaal."""
    laatste = laatste_aanpassingen(aanpassingen)
    groepen = {}
    for regel in regels:
        groepen.setdefault(bewerking(regel), []).append(regel)
    uitkomst = {}
    for (artikel, plek), lijst in groepen.items():
        if not artikel:
            continue
        signalen = {}
        for soort in SOORTEN:
            momenten = [m for m in (laatste.get((artikel, p, soort)) for p in (plek, "")) if m]
            signaal = bemet_signaal(lijst, soort, max(momenten, key=_tijdstip) if momenten else None)
            if signaal:
                signalen[soort] = signaal
        if signalen:
            uitkomst[(artikel, plek)] = signalen
    return uitkomst


def per_artikel(regels):
    """
    Eén regel per artikelnummer en werkplek, laatst gemaakt bovenaan: de registraties van
    nieuw naar oud, het aantal, de laatste registratie en het gemiddelde verschil (zoals
    overzicht: alleen over registraties waar werkelijk én gepland bekend zijn).
    """
    groepen = {}
    for regel in regels:
        groepen.setdefault(bewerking(regel), []).append(regel)
    uitkomst = []
    for (artikel, plek), lijst in groepen.items():
        lijst = nieuw_naar_oud(lijst)
        rij = {"artikelnummer": artikel, "bewerkingsplaats": plek, "regels": lijst,
               "aantal": len(lijst), "laatste": lijst[0]}
        for soort in SOORTEN:
            paren = [r for r in lijst if r[soort] is not None and r[f"plan_{soort}"] is not None]
            rij[f"verschil_{soort}"] = verschil_procent(
                _gemiddelde([r[soort] for r in paren]),
                _gemiddelde([r[f"plan_{soort}"] for r in paren]),
            )
        uitkomst.append(rij)
    return sorted(uitkomst, key=lambda r: _tijdstip(r["laatste"]["datum"]), reverse=True)


def melding_tekst(artikel, signalen):
    """(titel, tekst) voor de pushmelding 'Bemet aanpassen'."""
    namen = {"instel": ("Insteltijd", "min"), "cyclus": ("Cyclustijd", "sec/stuk")}
    regels = []
    for soort in SOORTEN:
        signaal = signalen.get(soort)
        if not signaal:
            continue
        naam, eenheid = namen[soort]
        teken = "+" if signaal["verschil"] > 0 else ""
        regels.append(
            f"{naam}: gepland {_tekst(signaal['gepland'])} {eenheid}, laatste keer "
            f"{teken}{signaal['verschil']:.0f}%. Advies: {_tekst(signaal['advies'])} {eenheid}."
        )
    return f"Bemet aanpassen: {artikel}", "\n".join(regels)


def _tekst(getal):
    return f"{getal:.1f}".replace(".", ",").replace(",0", "") if getal is not None else "-"


# ---------------- Wassen: cyclustijd uitgerekend door de app ----------------
# Bij Wassen vult de operator geen afkeur, insteltijd of cyclustijd in, alleen het aantal
# producten. Cyclustijd = bewerkingstijd (alle starts en stops samen) / aantal producten.

def is_wassen(plaats):
    """True voor de wasmachines (WAS001, WAS002)."""
    return str(plaats or "").strip().upper().startswith("WAS")


def bewerkingstijd_sec(runs):
    """Opgetelde tijd tussen start en stop van alle runs (regels uit order_starts), in seconden.
    Runs zonder stoptijd tellen niet mee; pauzes en niet-werktijd worden niet afgetrokken."""
    totaal = 0.0
    for run in runs or []:
        try:
            start = pd.to_datetime(run.get("gestart_op"), utc=True)
            stop = pd.to_datetime(run.get("gestopt_op"), utc=True)
        except (TypeError, ValueError):
            continue
        if start is None or stop is None or pd.isna(start) or pd.isna(stop) or stop <= start:
            continue
        totaal += (stop - start).total_seconds()
    return totaal


def cyclustijd_wassen(runs, aantal):
    """Cyclustijd in seconden per stuk, of None (geen aantal of geen tijd)."""
    try:
        aantal = int(aantal)
    except (TypeError, ValueError):
        return None
    tijd = bewerkingstijd_sec(runs)
    if aantal <= 0 or tijd <= 0:
        return None
    return round(tijd / aantal, 1)
