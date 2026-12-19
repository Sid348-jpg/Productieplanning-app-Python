"""
De drie kengetallen van Machinebenutting (percentages; None als ze niet te berekenen zijn):
- belading            = gepland / capaciteit
- benutting           = geproduceerd / capaciteit
- planbetrouwbaarheid = geproduceerd / gepland
"""


def procent(deel, geheel):
    return deel / geheel * 100 if geheel and geheel > 0 else None


def kengetallen(capaciteit, gepland, geproduceerd, plan_vergelijkbaar=True):
    """
    plan_vergelijkbaar=False als de geplande uren niet te vergelijken zijn met wat er gemaakt is
    (toekomstige week, of een week van vóór het bewaren van de planning): dan geen planbetrouwbaarheid.
    """
    return {
        "belading": procent(gepland, capaciteit),
        "benutting": procent(geproduceerd, capaciteit),
        "planbetrouwbaarheid": procent(geproduceerd, gepland) if plan_vergelijkbaar else None,
    }


def totaal(regels, plan_vergelijkbaar=True):
    """
    Totalen van een selectie machines. Een reservemachine telt met zijn uren mee,
    maar niet met zijn capaciteit (zelfde regel als bij de benutting).
    regels: lijst met {"week_capa", "gepland", "uren", "reserve"} (en eventueel "achterstand").
    """
    capaciteit = sum(r["week_capa"] for r in regels if r["week_capa"] > 0 and not r.get("reserve"))
    gepland = sum(r["gepland"] for r in regels)
    geproduceerd = sum(r["uren"] for r in regels)
    return {
        "capaciteit": capaciteit,
        "gepland": gepland,
        "geproduceerd": geproduceerd,
        "achterstand": sum(r.get("achterstand", 0) for r in regels),
        "belading_incl_achterstand": procent(gepland + sum(r.get("achterstand", 0) for r in regels), capaciteit),
        **kengetallen(capaciteit, gepland, geproduceerd, plan_vergelijkbaar),
    }
