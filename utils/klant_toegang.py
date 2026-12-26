"""
Klantenapp, kant van de verkoop: klanten uitnodigen, toegang intrekken, eigen contactgegevens, leverdatums
goedkeuren en de pushmelding als er een datum wacht. Zonder Streamlit, zodat het te testen is. klantendb is altijd de
aparte klantendatabase met de servicesleutel; daarom controleert elke functie hier zelf wie wat mag.

- email is de ingelogde medewerker; alles=True is de beheerder (ziet en mag alles).
- De verkoop ziet alleen de eigen uitnodigingen en de klanten daarvan.
- Per klant hoort hooguit een verkoper; een uitnodiging van de beheerder telt daarbij niet mee.
"""
import datetime as dt
import re
import secrets

from utils.klant_orders import KLANTEN, ORDERS, VOORSTELLEN, _alles, sleutel
from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding
from utils.volg_melding import KANALEN

VERKOPERS = "verkopers"  # contactgegevens die de klant ziet
# Zonder tekens die op elkaar lijken (0/O, 1/l/I), want het wachtwoord wordt soms voorgelezen
TEKENS = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
# De klantenapp vraagt dan eerst om een eigen wachtwoord (zelfde naam in klantenapp/klant_scherm.py)
TIJDELIJK = {"tijdelijk_wachtwoord": True}
MAX_REGELS = 15  # zoveel leverdatums in een pushmelding, daarna "en nog N"


class NietToegestaan(Exception):
    """Mag niet of kan niet; de tekst is bedoeld voor de gebruiker."""


def schoon(email):
    return str(email or "").strip().lower()


def nieuw_wachtwoord():
    return "-".join("".join(secrets.choice(TEKENS) for _ in range(5)) for _ in range(4))


def datum_tekst(iso):
    return dt.date.fromisoformat(iso).strftime("%d-%m-%Y") if iso else "geen"


def laad_uitnodigingen(klantendb):
    velden = "user_id, email, klant, actief, uitgenodigd_door, uitgenodigd_op"
    return _alles(klantendb, KLANTEN, velden, ("user_id",))


def mijn_uitnodigingen(rijen, email, alles):
    """De uitnodigingen die deze medewerker mag zien, op klant en e-mail."""
    eigen = [r for r in rijen if alles or schoon(r["uitgenodigd_door"]) == schoon(email)]
    return sorted(eigen, key=lambda r: (r["klant"].lower(), r["email"]))


def mijn_klanten(rijen, email, alles):
    """Klantnamen met een actieve uitnodiging die deze medewerker mag zien."""
    return {r["klant"] for r in mijn_uitnodigingen(rijen, email, alles) if r["actief"]}


def nodig_uit(klantendb, klant_email, klant, door, alles, beheerder, klantnamen):
    """
    Maakt het account en de koppeling aan de klant. Geeft het tijdelijke wachtwoord terug (wordt nergens
    bewaard). Een ingetrokken e-mailadres wordt opnieuw actief, met een nieuw wachtwoord.
    """
    klant_email = schoon(klant_email)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", klant_email):
        raise NietToegestaan("Vul een geldig e-mailadres in.")
    if klant not in klantnamen:
        raise NietToegestaan("Kies een klant uit de lijst.")
    rijen = laad_uitnodigingen(klantendb)
    bekend = next((r for r in rijen if r["email"] == klant_email), None)
    if bekend and bekend["actief"]:
        raise NietToegestaan(f"{klant_email} heeft al toegang. Trek die eerst in om opnieuw uit te nodigen.")
    eigen = {schoon(door), schoon(beheerder)}
    if not alles and any(r["actief"] and r["klant"] == klant and schoon(r["uitgenodigd_door"]) not in eigen
                         for r in rijen):
        raise NietToegestaan(f"{klant} hoort al bij een andere verkoper. Vraag de beheerder.")

    wachtwoord = nieuw_wachtwoord()
    rij = {"email": klant_email, "klant": klant, "actief": True, "uitgenodigd_door": schoon(door),
           "uitgenodigd_op": dt.datetime.now(dt.timezone.utc).isoformat()}
    accounts = klantendb.auth.admin
    if bekend:
        accounts.update_user_by_id(bekend["user_id"], {"password": wachtwoord, "user_metadata": TIJDELIJK})
        klantendb.table(KLANTEN).update(rij).eq("user_id", bekend["user_id"]).execute()
        return wachtwoord
    nieuw = accounts.create_user({"email": klant_email, "password": wachtwoord, "email_confirm": True,
                                  "user_metadata": TIJDELIJK}).user
    try:
        klantendb.table(KLANTEN).insert({**rij, "user_id": nieuw.id}).execute()
    except Exception:
        accounts.delete_user(nieuw.id)  # net gemaakt en nergens aan gekoppeld: anders lukt opnieuw niet
        raise
    return wachtwoord


def trek_in(klantendb, user_id, email, alles):
    """De klant ziet meteen niets meer; het account en de orders blijven bestaan."""
    if not any(r["user_id"] == user_id for r in mijn_uitnodigingen(laad_uitnodigingen(klantendb), email, alles)):
        raise NietToegestaan("Deze uitnodiging is niet van jou.")
    klantendb.table(KLANTEN).update({"actief": False}).eq("user_id", user_id).execute()


def laad_contact(klantendb, email):
    """De eigen contactgegevens die de klant ziet, of None als ze nog niet zijn ingevuld."""
    rijen = klantendb.table(VERKOPERS).select("naam, telefoon").eq("email", schoon(email)).execute().data
    return rijen[0] if rijen else None


def bewaar_contact(klantendb, email, naam, telefoon):
    """Alleen de eigen gegevens: email is altijd de ingelogde medewerker."""
    naam, telefoon = " ".join(str(naam or "").split()), " ".join(str(telefoon or "").split())
    if not naam:
        raise NietToegestaan("Vul je naam in.")
    if not re.fullmatch(r"\+?[\d ()-]{8,25}", telefoon):
        raise NietToegestaan("Vul een geldig telefoonnummer in, bijvoorbeeld +31 174 000 000.")
    klantendb.table(VERKOPERS).upsert({
        "email": schoon(email), "naam": naam, "telefoon": telefoon,
        "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat()}, on_conflict="email").execute()


def laad_voorstellen(klantendb):
    """Wachtende leverdatums met de gegevens van de order: nieuw = datum uit Bemet, oud = wat de klant ziet."""
    nummers = ("productienummer", "artikelnummer")
    wachtend = _alles(klantendb, VOORSTELLEN, "*", nummers)
    if not wachtend:
        return []
    orders = {sleutel(o): o for o in _alles(
        klantendb, ORDERS, "productienummer, artikelnummer, klant, project, omschrijving, leverdatum, zichtbaar",
        nummers)}
    uit = []
    for v in wachtend:
        order = orders.get(sleutel(v))
        if order and order["zichtbaar"]:
            uit.append({**order, "oud": order["leverdatum"], "nieuw": v["leverdatum"],
                        "gemeld": bool(v.get("gemeld"))})
    return sorted(uit, key=lambda v: (v["klant"].lower(), v["nieuw"], v["productienummer"]))


def _van_order(vraag, voorstel):
    return (vraag.eq("productienummer", voorstel["productienummer"])
            .eq("artikelnummer", voorstel["artikelnummer"]))


def keur_goed(klantendb, voorstel, email, alles):
    """
    De klant ziet voortaan de nieuwe datum. Eerst het voorstel weg, alleen als het nog dezelfde datum is:
    zo wordt nooit een datum goedgekeurd die niet op het scherm stond. Gaat het daarna mis, dan maakt
    klant_doorgeven.py het voorstel vanzelf opnieuw.
    """
    rijen = laad_uitnodigingen(klantendb)
    order = _van_order(klantendb.table(ORDERS).select("klant"), voorstel).execute().data
    if not order or order[0]["klant"] not in mijn_klanten(rijen, email, alles):
        raise NietToegestaan("Deze klant is niet door jou uitgenodigd.")
    weg = _van_order(klantendb.table(VOORSTELLEN).delete(), voorstel).eq("leverdatum", voorstel["nieuw"])
    if not weg.execute().data:
        raise NietToegestaan("Deze leverdatum is intussen gewijzigd of al goedgekeurd. Bekijk de lijst opnieuw.")
    _van_order(klantendb.table(ORDERS).update({
        "leverdatum": voorstel["nieuw"], "bijgewerkt": dt.datetime.now(dt.timezone.utc).isoformat(),
    }), voorstel).execute()


def melding_tekst(voorstellen):
    regels = [f"{v['klant']} · order {v['productienummer']} · {v['artikelnummer']}: "
              f"{datum_tekst(v['oud'])} -> {datum_tekst(v['nieuw'])}" for v in voorstellen[:MAX_REGELS]]
    if len(voorstellen) > MAX_REGELS:
        regels.append(f"en nog {len(voorstellen) - MAX_REGELS}")
    return "\n".join(regels)


def stuur_voorstel_meldingen(planning, klantendb, geheim):
    """
    Een melding per medewerker met de nieuwe wachtende leverdatums van de eigen klanten. Geeft (aantal
    verstuurd, foutteksten). Mislukt het versturen of is er nog geen kanaal, dan gaat het de volgende keer mee.
    """
    nieuw = [v for v in laad_voorstellen(klantendb) if not v["gemeld"]]
    if not nieuw:
        return 0, []
    rechten = planning.table("gebruikers_toegang").select("email, mag_klanten").execute().data or []
    mag = {schoon(r["email"]) for r in rechten if r.get("mag_klanten")} | {schoon(geheim.get("BEHEERDER_EMAIL"))}
    kanalen = {schoon(r["email"]): r["kanaal"]
               for r in planning.table(KANALEN).select("email, kanaal").execute().data or []}
    rijen = laad_uitnodigingen(klantendb)
    verstuurd, fouten, gelukt, mislukt = 0, [], set(), set()
    for email in sorted({schoon(r["uitgenodigd_door"]) for r in rijen if r["actief"]} & mag):
        eigen = mijn_klanten(rijen, email, alles=False)
        regels = [v for v in nieuw if v["klant"] in eigen]
        instellingen = ntfy_instellingen({**geheim, "KLANT": kanalen.get(email)}, "KLANT")
        if not regels or instellingen is None:
            continue
        titel = ("1 leverdatum wacht op goedkeuring" if len(regels) == 1
                 else f"{len(regels)} leverdatums wachten op goedkeuring")
        try:
            verstuur_melding(instellingen, titel, melding_tekst(regels), NORMAAL, ("calendar",))
        except RuntimeError as fout:
            fouten.append(str(fout))
            mislukt |= {sleutel(v) for v in regels}
            continue
        verstuurd += 1
        gelukt |= {sleutel(v) for v in regels}
    for v in nieuw:
        if sleutel(v) in gelukt - mislukt:
            (_van_order(klantendb.table(VOORSTELLEN).update({"gemeld": True}), v)
             .eq("leverdatum", v["nieuw"]).execute())
    return verstuurd, fouten
