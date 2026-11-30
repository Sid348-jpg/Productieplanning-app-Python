"""
Hervatten van orders die door een storing of onderhoud automatisch gestopt zijn.

Als een melding Opgelost wordt gezet of verwijderd, vraagt de app per order
of hij hervat moet worden. Hier staat de rekenlogica (zonder database),
zodat die met kleine voorbeelddata te testen is.
"""

import pandas as pd

from utils.status import _is_leeg, _sleutel

ZELFDE = "zelfde"
VERPLAATST = "verplaatst"
NIET = "niet"
HERVAT_KEUZES = [ZELFDE, VERPLAATST, NIET]


def _tijd(waarde):
    """Tijd uit Supabase als vergelijkbare UTC-tijd (of None)."""
    if _is_leeg(waarde):
        return None
    try:
        return pd.to_datetime(waarde, utc=True)
    except Exception:
        return None


def te_hervatten(gestopte_runs, alle_runs, gereed_regels):
    """
    Welke door een storing gestopte runs nog hervat kunnen worden.

    gestopte_runs: runs uit order_starts met gestopt_door_storing = deze storing
    alle_runs:     alle runs van dezelfde orders (om nieuwere starts te zien)
    gereed_regels: regels uit afkeur_registraties met gereed = True

    Een run valt af als de bewerking (order + bewerkingsplaats):
    - al gereedgemeld is,
    - nu al weer loopt (een open run), of
    - daarna al opnieuw gestart is.
    Per bewerking blijft hoogstens één run over (de laatste).
    """
    gereed = {
        _sleutel(r.get("productieordernr"), r.get("bewerkingsplaats"))
        for r in gereed_regels
    }

    per_sleutel = {}
    for run in alle_runs:
        sleutel = _sleutel(run.get("productieordernr"), run.get("bewerkingsplaats"))
        per_sleutel.setdefault(sleutel, []).append(run)

    uitkomst = {}
    for run in gestopte_runs:
        sleutel = _sleutel(run.get("productieordernr"), run.get("bewerkingsplaats"))
        if not sleutel[0] or sleutel in gereed:
            continue
        start = _tijd(run.get("gestart_op"))
        if start is None:
            continue
        later_gestart = False
        for ander in per_sleutel.get(sleutel, []):
            if ander.get("id") == run.get("id"):
                continue
            ander_start = _tijd(ander.get("gestart_op"))
            if _is_leeg(ander.get("gestopt_op")) or (
                ander_start is not None and ander_start > start
            ):
                later_gestart = True
                break
        if later_gestart:
            continue
        vorige = uitkomst.get(sleutel)
        if vorige is None or _tijd(vorige.get("gestart_op")) < start:
            uitkomst[sleutel] = run

    return sorted(
        uitkomst.values(),
        key=lambda r: (str(r.get("bewerkingsplaats") or ""), str(r.get("productieordernr") or "")),
    )


def hervat_starttijd(eind, nu):
    """Standaard starttijd bij hervatten: eindtijd van de storing,
    of nu als er geen eindtijd is of die nog in de toekomst ligt."""
    if eind is None or eind > nu:
        return nu
    return eind


def run_machine(run):
    """De machine waarop een run draaide (leeg -> de bewerkingsplaats)."""
    machine = str(run.get("machine") or "").strip()
    return machine or str(run.get("bewerkingsplaats") or "").strip()
