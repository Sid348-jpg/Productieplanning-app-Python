# Voormontage: eigen voorraad van de assemblage die niet in Bemet staat (bijv. voor KL300).
# Regels en pushmelding, zonder Streamlit, zodat het te testen is.
import datetime as dt
from zoneinfo import ZoneInfo

from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding

NTFY_KANAAL = "NTFY_KANAAL_VOORMONTAGE"
GEBOUWD, GEBRUIKT, TELLING = "gebouwd", "gebruikt", "telling"
SOORTEN = {GEBOUWD: "Gebouwd", GEBRUIKT: "Gebruikt", TELLING: "Geteld"}
WEKEN_HISTORIE = 8
TIJDZONE = ZoneInfo("Europe/Amsterdam")


def schoon_artikel(tekst):
    return str(tekst or "").strip().upper()


def mutatie_aantal(soort, aantal, voorraad):
    """
    Het aantal dat erbij (+) of eraf (-) gaat. Bij tellen is 'aantal' wat er nu ligt.
    Geeft een ValueError met uitleg als het niet kan.
    """
    aantal = int(aantal)
    if soort == TELLING:
        if aantal < 0:
            raise ValueError("Het getelde aantal kan niet onder 0 zijn.")
        return aantal - int(voorraad)
    if aantal < 1:
        raise ValueError("Vul een aantal van 1 of meer in.")
    if soort == GEBOUWD:
        return aantal
    if aantal > voorraad:
        raise ValueError(f"Er liggen er maar {voorraad}. Klopt dat niet, kies dan 'Geteld'.")
    return -aantal


def onder_minimum(product):
    """Minimum 0 = geen minimum."""
    return product["voorraad"] < product["minimum"]


def melding_nodig(product, nieuwe_voorraad):
    """Alleen op het moment dat de voorraad onder het minimum zakt (niet bij elke boeking erna)."""
    return bool(product["melding"]) and nieuwe_voorraad < product["minimum"] <= product["voorraad"]


def stuur_melding(geheim, product, nieuwe_voorraad, door=""):
    """True = verstuurd, False = geen kanaal ingesteld. Een fout van de server gaat door."""
    instellingen = ntfy_instellingen(geheim, NTFY_KANAAL)
    if instellingen is None:
        return False
    titel = f"Voormontage bijbouwen: {product['artikelnummer']}"
    regels = [
        product.get("omschrijving") or "",
        f"Nog {nieuwe_voorraad} op voorraad (minimum {product['minimum']}).",
        f"Geboekt door {door}" if door else "",
    ]
    verstuur_melding(instellingen, titel, "\n".join(r for r in regels if r), NORMAAL, ("warning",))
    return True


def lokale_tijd(tekst):
    """Tijdstip uit de database in Nederlandse tijd (None als het ontbreekt)."""
    if not tekst:
        return None
    return dt.datetime.fromisoformat(str(tekst).replace("Z", "+00:00")).astimezone(TIJDZONE)


def historie_regels(mutaties):
    """Regels voor de tabel Historie (volgorde blijft zoals aangeleverd)."""
    regels = []
    for m in mutaties:
        op = lokale_tijd(m.get("op"))
        datum = m.get("productiedatum")
        regels.append({
            "Wanneer": f"{op:%d-%m %H:%M}" if op else "",
            "Artikelnummer": m["artikelnummer"],
            "Wat": SOORTEN.get(m["soort"], m["soort"]),
            "Aantal": f"{m['aantal']:+d}",
            "Productiedatum": f"{dt.date.fromisoformat(datum):%d-%m-%Y}" if datum else "",
            "Door": str(m.get("door") or "").split("@")[0],
        })
    return regels


def gebouwd_per_week(mutaties):
    """
    Gebouwd per artikel per week: (weekkopjes van oud naar nieuw, rijen).
    De week is die van de productiedatum, anders die van het boeken.
    """
    totalen, weken = {}, set()
    for m in mutaties:
        if m["soort"] != GEBOUWD:
            continue
        if m.get("productiedatum"):
            dag = dt.date.fromisoformat(m["productiedatum"])
        elif m.get("op"):
            dag = lokale_tijd(m["op"]).date()
        else:
            continue
        week = dag.isocalendar()[:2]
        weken.add(week)
        per_week = totalen.setdefault(m["artikelnummer"], {})
        per_week[week] = per_week.get(week, 0) + m["aantal"]
    volgorde = sorted(weken)
    kopjes = [f"wk {week}" for _jaar, week in volgorde]
    rijen = [
        dict({"Artikelnummer": artikel},
             **{kopje: totalen[artikel].get(week, 0) for kopje, week in zip(kopjes, volgorde)})
        for artikel in sorted(totalen)
    ]
    return kopjes, rijen
