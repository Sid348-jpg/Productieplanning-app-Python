"""
Machines binnen een bewerkingsplaats.

De meeste bewerkingsplaatsen zijn één machine.
Alleen de bewerkingsplaatsen hieronder bestaan uit meerdere machines.
Wordt gebruikt bij storing/onderhoud melden en bij het
verlagen van de capaciteit in de Productieplanning.
"""

MACHINES_PER_PLAATS = {
    "DR0042": ["Sprint 65-2", "Sprint 65-3"],
    "DR0043": ["Star SR38-1", "Star SR38-2"],
}


def machines_van(bewerkingsplaats):
    """Geeft de lijst met machines van een bewerkingsplaats.
    Een gewone bewerkingsplaats is zelf één machine."""
    if bewerkingsplaats in MACHINES_PER_PLAATS:
        return MACHINES_PER_PLAATS[bewerkingsplaats]
    return [bewerkingsplaats]


def aantal_machines(bewerkingsplaats):
    """Hoeveel machines er in een bewerkingsplaats staan (meestal 1)."""
    return len(machines_van(bewerkingsplaats))