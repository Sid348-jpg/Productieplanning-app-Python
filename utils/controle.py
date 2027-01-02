import datetime as dt

from data.bewerkingsplaatsen import groep_van, juiste_plaats
from utils.opslag import laad_gegevens
from utils.overgeslagen import bereken_overgeslagen, voeg_routes_samen
from utils.pce import AMS, haal_alles, lokale_tijd

# Een meetrapport is alleen nodig voor machinegroep A t/m E
RAPPORT_GROEPEN = ["A", "B", "C", "D", "E"]

TYPES = {
    "overgeslagen": {"tekst": "Stap overgeslagen", "tekst_kleur": "#ffffff", "achter": "#b00020"},
    "loopt": {"tekst": "Loopt nog", "tekst_kleur": "#a35a00", "achter": "#fde8cc"},
    "gestopt": {"tekst": "Gestopt, niet gereed gemeld", "tekst_kleur": "#a35a00", "achter": "#fde8cc"},
    "tijden": {"tekst": "Gereed, tijden ontbreken", "tekst_kleur": "#b00020", "achter": "#fbe0e0"},
    "zonder_start": {"tekst": "Gereed, zonder start in de app", "tekst_kleur": "#b00020", "achter": "#fbe0e0"},
    "rapport": {"tekst": "Gereed, geen meetrapport", "tekst_kleur": "#1a4fa3", "achter": "#dbe8fb"},
}


def rapport_nodig(machine):
    return groep_van(machine) in RAPPORT_GROEPEN


def datum_tekst(datum):
    return datum.strftime("%d-%m %H:%M")


def sinds_tekst(datum, nu):
    uren = (nu - datum).total_seconds() / 3600
    if uren < 1:
        return "minder dan 1 uur"
    if uren < 48:
        return f"{int(uren)} uur"
    return f"{int(uren // 24)} dagen"


START_KOLOMMEN = (
    "id, productieordernr, artikelnummer, bewerkingsplaats, machine, operator, "
    "gestart_op, gestopt_op"
)


def haal_starts():
    """Alle starts, met de reden bij een overgeslagen stap. Bestaat die kolom nog niet
    (SQL nog niet uitgevoerd), dan zonder reden."""
    try:
        return haal_alles("order_starts", START_KOLOMMEN + ", overgeslagen_reden")
    except Exception:
        return haal_alles("order_starts", START_KOLOMMEN)


def overgeslagen_bevindingen(starts=None, registraties=None):
    """Overgeslagen stappen (groep F niet gestart, order wel verder gegaan)."""
    from utils.pce_route import productie_gereed_datums

    if starts is None:
        starts = haal_starts()
    if registraties is None:
        registraties = haal_alles(
            "afkeur_registraties",
            "id, productieordernr, artikelnummer, bewerkingsplaats, machine, operator, gereed, "
            "aangemaakt_op",
        )
    routes, _ = laad_gegevens("routes")
    weekbezetting, _ = laad_gegevens("weekbezetting")
    # Ook de huidige weekbezetting meenemen (voor als de routes nog niet bewaard zijn)
    routes = voeg_routes_samen(routes, weekbezetting)
    return bereken_overgeslagen(
        routes, starts, registraties, productie_gereed_datums(), lokale_tijd
    )


def bereken_bevindingen():
    """Orders die niet (volledig) zijn afgerond of niet goed zijn ingevuld, oudste eerst."""
    registraties = haal_alles(
        "afkeur_registraties",
        "id, productieordernr, artikelnummer, bewerkingsplaats, machine, operator, gereed, "
        "insteltijd_min, cyclustijd_sec, meetrapporten, aangemaakt_op",
    )
    starts = haal_starts()
    nu = dt.datetime.now(AMS).replace(tzinfo=None)

    # Alles per bewerking (productieorder + geplande bewerkingsplaats) bij elkaar zetten
    bewerkingen = {}

    def bewerking_van(nr, plaats, artikel):
        sleutel = (str(nr), plaats)
        if sleutel not in bewerkingen:
            bewerkingen[sleutel] = {
                "nr": str(nr),
                "plaats": plaats,
                "artikel": str(artikel or ""),
                "runs": [],
                "regs": [],
            }
        return bewerkingen[sleutel]

    for s in starts:
        plaats = juiste_plaats(s.get("bewerkingsplaats") or s.get("machine") or "")
        bewerking_van(s.get("productieordernr"), plaats, s.get("artikelnummer"))["runs"].append(s)
    for r in registraties:
        plaats = juiste_plaats(r.get("bewerkingsplaats") or r.get("machine") or "")
        bewerking_van(r.get("productieordernr"), plaats, r.get("artikelnummer"))["regs"].append(r)

    bevindingen = []
    for b in bewerkingen.values():
        basis = {"nr": b["nr"], "artikel": b["artikel"], "plaats": b["plaats"]}
        open_runs = [r for r in b["runs"] if not r.get("gestopt_op")]
        gestopt = [r for r in b["runs"] if r.get("gestopt_op")]
        gereed_regs = [r for r in b["regs"] if r.get("gereed")]

        for r in open_runs:
            sinds = lokale_tijd(r["gestart_op"])
            uren = (nu - sinds).total_seconds() / 3600
            bevindingen.append(
                {
                    **basis,
                    "type": "loopt",
                    "machine": r.get("machine") or "",
                    "operator": r.get("operator") or "",
                    "sinds": sinds,
                    "rood": uren > 24,
                    "toelichting": "Loopt al langer dan 24 uur: vergeten te stoppen?"
                    if uren > 24
                    else "Order is gestart en loopt nog",
                }
            )

        if not open_runs and gestopt and not gereed_regs:
            laatste = max(gestopt, key=lambda r: lokale_tijd(r["gestopt_op"]))
            sinds = lokale_tijd(laatste["gestopt_op"])
            uren = (nu - sinds).total_seconds() / 3600
            bevindingen.append(
                {
                    **basis,
                    "type": "gestopt",
                    "machine": laatste.get("machine") or "",
                    "operator": laatste.get("operator") or "",
                    "sinds": sinds,
                    "rood": uren > 48,
                    "toelichting": "Afkeur geregistreerd, maar de bewerking is niet gereed gemeld"
                    if b["regs"]
                    else "Gestopt met Nee, of de afkeur-pop-up is niet opgeslagen",
                }
            )

        for r in gereed_regs:
            gevuld = {
                **basis,
                "machine": r.get("machine") or "",
                "operator": r.get("operator") or "",
                "sinds": lokale_tijd(r.get("aangemaakt_op")) or nu,
                "rood": False,
            }
            if r.get("insteltijd_min") is None or r.get("cyclustijd_sec") is None:
                bevindingen.append(
                    {
                        **gevuld,
                        "type": "tijden",
                        "toelichting": "Insteltijd of cyclustijd niet ingevuld, dus geen PCE",
                    }
                )
            if not b["runs"]:
                bevindingen.append(
                    {
                        **gevuld,
                        "type": "zonder_start",
                        "toelichting": "Geen start en stop vastgelegd, dus geen PCE",
                    }
                )
            # Het rapport mag ook bij een andere registratie van dezelfde bewerking zitten
            if rapport_nodig(r.get("machine") or "") and not any(
                x.get("meetrapporten") for x in b["regs"]
            ):
                bevindingen.append(
                    {
                        **gevuld,
                        "type": "rapport",
                        "registratie_id": r.get("id"),
                        "toelichting": "Geen meetrapport bijgevoegd",
                    }
                )

    bevindingen += overgeslagen_bevindingen(starts, registraties)
    bevindingen.sort(key=lambda x: x["sinds"])
    return bevindingen