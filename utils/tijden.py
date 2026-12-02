"""
Controle van insteltijd en cyclustijd: werkelijk (ingevuld bij afkeur/gereedmelden)
tegenover gepland (uit de Bemet-weekbezetting).

Eenheden (nooit door elkaar):
- insteltijd altijd in minuten
- cyclustijd altijd in seconden per stuk
In de weekbezetting staan beide in minuten; de cyclustijd wordt hier omgerekend.
"""

import pandas as pd

from utils.status import _sleutel

# Grenzen voor de kleur van het verschil (werkelijk t.o.v. gepland, in %).
# Sneller dan gepland of tot GRENS_GROEN% langzamer = groen,
# tot GRENS_ORANJE% langzamer = oranje, daarboven rood.
GRENS_GROEN = 5
GRENS_ORANJE = 20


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
