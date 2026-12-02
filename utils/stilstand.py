# Rekent de kosten van stilstand (storingen en onderhoud) uit.
# Alleen rekenwerk, geen database en geen Streamlit: zo is alles met tests te controleren.
# De meldingen komen uit de tabel "storingen" van de Productieplanning (alleen lezen).
# Zie Rules/downtime-costs.md voor de regels.
import datetime as dt
from zoneinfo import ZoneInfo

from data.bewerkingsplaatsen import juiste_plaats
from data.machines import machines_van
from utils.werktijd import rooster_minuten

AMS = ZoneInfo("Europe/Amsterdam")

# Soort in de database -> naam in de app (zelfde als de Productieplanning)
SOORTEN = {
    "Storing": "Ongeplande stilstand (storing)",
    "Onderhoud": "Geplande stilstand (onderhoud)",
}

# Welk tarief per uur gebruikt wordt voor de stilstand (keuze op de pagina)
TARIEF_KEUZES = {
    "integrale_kostprijs": "Integrale kostprijs (machine + operator + overhead)",
    "kostprijs_tarief": "Machine + operator",
    "machine_tarief": "Alleen machine-uurtarief",
}


def lokale_tijd(waarde):
    """Tijd uit Supabase (tekst of datetime) -> Nederlandse tijd zonder tijdzone; anders None."""
    if waarde is None or waarde == "":
        return None
    try:
        if isinstance(waarde, dt.datetime):
            tijd = waarde
        else:
            tijd = dt.datetime.fromisoformat(str(waarde).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if tijd.tzinfo is None:
        # Zonder tijdzone: UTC, net als de Productieplanning (Supabase bewaart in UTC)
        tijd = tijd.replace(tzinfo=dt.timezone.utc)
    return tijd.astimezone(AMS).replace(tzinfo=None)


def aandeel_machines(plaats, machine):
    """
    Welk deel van de bewerkingsplaats stilstaat.
    DR0042/DR0043 hebben twee machines: één machine stil = 0,5; 'Beide' of leeg = 1.
    """
    alle = machines_van(plaats)
    machine = str(machine or "").strip()
    if machine and machine not in ("Beide", plaats) and machine in alle:
        return 1 / len(alle)
    return 1.0


def stilstand_regels(meldingen, nu, vanaf=None, vrije_dagen=()):
    """
    Eén regel per melding met de stilstand in werkuren.
    - Open melding (geen eindtijd) of eindtijd in de toekomst: tot nu.
    - Alleen het deel vanaf `vanaf` (begin van de gekozen periode) telt mee.
    - Alleen uren binnen het rooster (werktijd), zonder vrije dagen.
    """
    regels = []
    for melding in meldingen or []:
        soort = str(melding.get("soort") or "")
        plaats = juiste_plaats(str(melding.get("bewerkingsplaats") or "").strip())
        start = lokale_tijd(melding.get("start_tijd"))
        if soort not in SOORTEN or not plaats or start is None:
            continue
        eind = lokale_tijd(melding.get("eind_tijd"))
        tot = nu if eind is None else min(eind, nu)
        van = max(start, vanaf) if vanaf else start
        uren = rooster_minuten(van, tot, vrije_dagen) / 60 if tot > van else 0.0
        regels.append(
            {
                "id": melding.get("id"),
                "plaats": plaats,
                "machine": str(melding.get("machine") or ""),
                "soort": soort,
                "status": str(melding.get("status") or ""),
                "oorzaak": str(melding.get("oorzaak") or ""),
                "start": start,
                "eind": eind,
                "open": eind is None,
                "aandeel": aandeel_machines(plaats, melding.get("machine")),
                "uren": uren,
            }
        )
    return regels


def met_kosten(regels, tarieven):
    """
    Kosten per regel = werkuren × aandeel machines × tarief per uur van de bewerkingsplaats.
    tarieven = {plaats: tarief per uur of None}. Geen tarief: kosten None.
    """
    uitkomst = []
    for regel in regels:
        tarief = tarieven.get(regel["plaats"])
        kosten = regel["uren"] * regel["aandeel"] * tarief if tarief is not None else None
        uitkomst.append({**regel, "tarief": tarief, "kosten": kosten})
    return uitkomst


def per_plaats(regels):
    """Per bewerkingsplaats: uren en kosten van storing en onderhoud apart."""
    totaal = {}
    for r in regels:
        rij = totaal.setdefault(
            r["plaats"],
            {"plaats": r["plaats"], "Storing_uren": 0.0, "Storing_kosten": 0.0,
             "Onderhoud_uren": 0.0, "Onderhoud_kosten": 0.0, "zonder_tarief": False},
        )
        rij[f"{r['soort']}_uren"] += r["uren"] * r["aandeel"]
        if r["kosten"] is None:
            if r["uren"] > 0:
                rij["zonder_tarief"] = True
        else:
            rij[f"{r['soort']}_kosten"] += r["kosten"]
    for rij in totaal.values():
        rij["totaal_kosten"] = rij["Storing_kosten"] + rij["Onderhoud_kosten"]
    return sorted(totaal.values(), key=lambda r: -r["totaal_kosten"])


def per_maand(regels, nu, vanaf=None, vrije_dagen=()):
    """
    Kosten per maand en soort. Een melding over meerdere maanden wordt per maand
    gesplitst (werkuren in die maand × aandeel × tarief).
    Geeft een lijst met {'maand': '2026-11', 'soort', 'kosten'}.
    """
    uitkomst = {}
    for r in regels:
        if r["tarief"] is None:
            continue
        tot = nu if r["eind"] is None else min(r["eind"], nu)
        van = max(r["start"], vanaf) if vanaf else r["start"]
        maand_start = dt.datetime(van.year, van.month, 1)
        while maand_start < tot:
            volgende = dt.datetime(
                maand_start.year + (maand_start.month == 12), maand_start.month % 12 + 1, 1
            )
            uren = rooster_minuten(max(van, maand_start), min(tot, volgende), vrije_dagen) / 60
            if uren > 0:
                sleutel = (maand_start.strftime("%Y-%m"), r["soort"])
                uitkomst[sleutel] = uitkomst.get(sleutel, 0.0) + uren * r["aandeel"] * r["tarief"]
            maand_start = volgende
    return [
        {"maand": maand, "soort": soort, "kosten": kosten}
        for (maand, soort), kosten in sorted(uitkomst.items())
    ]


def periode_start(keuze, nu):
    """Begin van de gekozen periode (None = alles)."""
    if keuze == "Dit jaar":
        return dt.datetime(nu.year, 1, 1)
    if keuze == "Deze maand":
        return dt.datetime(nu.year, nu.month, 1)
    if keuze == "Laatste 12 maanden":
        return dt.datetime(nu.year - 1, nu.month, 1)
    return None
