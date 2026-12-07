"""
Machines binnen een bewerkingsplaats.

De meeste bewerkingsplaatsen zijn één machine.
Alleen de bewerkingsplaatsen hieronder bestaan uit meerdere machines.
Wordt gebruikt bij storing/onderhoud melden, bij het
verlagen van de capaciteit in de Productieplanning en bij
Order starten (de operator kiest dan de machine zelf, zodat
op elke machine een eigen order kan lopen).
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

def plaats_van_machine(machine):
    """Bewerkingsplaats bij een machine, bijv. 'Sprint 65-2' -> 'DR0042'.
    Is het geen losse machine, dan komt de waarde zelf terug."""
    machine = str(machine or "").strip()
    for plaats, machines in MACHINES_PER_PLAATS.items():
        if machine in machines:
            return plaats
    return machine


def machine_sleutel(bewerkingsplaats, machine):
    """Sleutel waarmee storingen en onderhoud een machine aanwijzen: de machinenaam bij
    DR0042/DR0043 (twee machines), anders de bewerkingsplaats zelf."""
    return machine if bewerkingsplaats in MACHINES_PER_PLAATS else bewerkingsplaats
