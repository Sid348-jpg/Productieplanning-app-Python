"""
Pushmelding (ntfy, zie utils/ntfy.py) met de orders die de assemblage op "klaar" heeft gezet
(Assemblageplanning, GW en THG).

assemblage_herinnering.py (Windows Taakplanner) stuurt op maandag, dinsdag en donderdag om 8:30 en
15:30 één melding met alles wat sinds de vorige melding klaar is gezet. Wat op woensdag klaar komt
gaat dus donderdagochtend mee, en vrijdag (en het weekend) maandagochtend.

Instelling in de secrets op de pc (nooit in de code):
    NTFY_KANAAL_ASSEMBLAGE = "..."   # lange, onraadbare kanaalnaam
"""
from utils import assemblage
from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding

NTFY_KANAAL = "NTFY_KANAAL_ASSEMBLAGE"
MELDDAGEN = (0, 1, 3)          # maandag, dinsdag, donderdag
# Ruim genomen: stond de pc om 8:30 uit, dan haalt de Taakplanner de melding later die dag in
BEGIN_UUR, EIND_UUR = 8, 18
MAX_REGELS = 30
PER_KEER = 1000                # Supabase geeft niet meer regels in één keer


def meldmoment(nu):
    """True op een meldag tussen 8:00 en 18:00 (lokale tijd van de pc)."""
    return nu.weekday() in MELDDAGEN and BEGIN_UUR <= nu.hour < EIND_UUR


def sleutel(rij):
    return f"{rij['productienummer']}|{rij['artikelnummer']}"


def klaar_vinkjes(supabase):
    """Alle regels die nu op klaar staan, oudste eerst."""
    rijen = []
    while True:
        deel = (
            supabase.table("assemblage_status")
            .select("productienummer, artikelnummer, bijgewerkt")
            .eq("status", "klaar").order("bijgewerkt")
            .order("productienummer").order("artikelnummer")
            .range(len(rijen), len(rijen) + PER_KEER - 1).execute().data or []
        )
        rijen += deel
        if len(deel) < PER_KEER:
            return rijen


def klantnamen(supabase):
    """{(productienummer, artikelnummer): klant} uit de laatste import van de assemblageplanning."""
    antwoord = supabase.table("gegevens").select("data").eq("naam", assemblage.NAAM).execute().data or []
    orders = antwoord[0].get("data") if antwoord else None
    return {(o.get("productienummer"), o.get("artikelnummer")): o.get("klant", "") for o in orders or []}


def melding_tekst(rijen, klanten):
    """Titel en tekst van de melding."""
    titel = f"Assemblage: {len(rijen)} order{'s' if len(rijen) != 1 else ''} klaar"
    regels = []
    for r in rijen[:MAX_REGELS]:
        soort = "THG" if assemblage.is_thg(r["artikelnummer"]) else "GW"
        delen = [soort, f"order {r['productienummer']}", r["artikelnummer"],
                 klanten.get((r["productienummer"], r["artikelnummer"]), "")]
        regels.append(" · ".join(d for d in delen if d))
    if len(rijen) > MAX_REGELS:
        regels.append(f"en nog {len(rijen) - MAX_REGELS} (zie Assemblageplanning)")
    return titel, "\n".join(regels)


def stuur_klaar_melding(supabase, geheim, nu, gemeld):
    """
    gemeld: verzameling sleutels die al gemeld zijn.
    Geeft (aantal nieuwe orders, nieuwe verzameling om te bewaren); de verzameling is None als er
    niets verstuurd is. Een fout van de server gaat door (dan de volgende keer opnieuw).
    """
    instellingen = ntfy_instellingen(geheim, NTFY_KANAAL)
    if instellingen is None or not meldmoment(nu):
        return 0, None
    rijen = klaar_vinkjes(supabase)
    nieuw = [r for r in rijen if sleutel(r) not in gemeld]
    if not nieuw:
        return 0, None
    verstuur_melding(instellingen, *melding_tekst(nieuw, klantnamen(supabase)), NORMAAL, ("white_check_mark",))
    return len(nieuw), {sleutel(r) for r in rijen}
