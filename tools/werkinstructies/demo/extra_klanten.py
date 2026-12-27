"""Verzonnen klantendatabase voor de werkinstructies Klanten (één nep-database met de productieplanning)."""

import os

VERKOOP, BEHEER = "verkoop@voorbeeld.nl", "beheerder@voorbeeld.nl"
KV, KAS, MF = "Klant Voorbeeld BV", "Kassenbouw Voorbeeld BV", "Machinefabriek Voorbeeld"


def _klant(uid, email, klant, door, actief=True):
    return {"user_id": uid, "email": email, "klant": klant, "actief": actief, "uitgenodigd_door": door,
            "uitgenodigd_op": "2026-11-20T09:00:00+00:00"}


def _order(nr, art, klant, project, oms, aantal, lever, status, verzonden=None, moment="2026-12-07T14:20:00+00:00"):
    return {"productienummer": nr, "artikelnummer": art, "klant": klant, "project": project, "omschrijving": oms,
            "aantal": aantal, "leverdatum": lever, "status": status, "verzonden_op": verzonden, "zichtbaar": True,
            "bijgewerkt": moment}


def tabellen():
    uit = {
        "klant_gebruikers": [
            # user_id "demo" = de inlog van de demo-klantenapp
            _klant("demo", "klant@voorbeeld.nl", KV, BEHEER),
            _klant("k2", "inkoop@kassenbouw.voorbeeld", KAS, VERKOOP),
            _klant("k3", "planner@machinefabriek.voorbeeld", MF, VERKOOP, actief=False),
        ],
        "klant_orders": [
            _order("90904/001", "P.GW40.VB1", KV, "P-0904", "GW40 voorbeeldreductor", 6, "2026-12-09", "Gereed"),
            _order("91001/001", "P.GW40.VB1", KV, "P-1001", "GW40 voorbeeldreductor", 4, "2026-12-04", "Gereed"),
            _order("91005/001", "P.GW10.VB1", KV, "P-1005", "GW10 voorbeeldmotor", 10, "2026-12-16", "In productie"),
            _order("91007/001", "P.GW40.VB1", KV, "P-1007", "GW40 voorbeeldreductor", 5, "2027-01-07", "Gepland"),
            _order("90901/001", "P.GW10.VB1", KV, "P-0901", "GW10 voorbeeldmotor", 5, "2026-11-19", "Verzonden",
                   "2026-11-19"),
            _order("91006/001", "P.GW80.VB1", KAS, "P-1006", "GW80 voorbeeldreductor", 2, "2026-12-18", "Gepland"),
        ],
        "leverdatum_voorstellen": [
            {"productienummer": "91005/001", "artikelnummer": "P.GW10.VB1", "leverdatum": "2026-12-18", "gemeld": True},
            {"productienummer": "91006/001", "artikelnummer": "P.GW80.VB1", "leverdatum": "2026-12-23", "gemeld": True},
        ],
        "verkopers": [{"email": BEHEER, "naam": "Sara Voorbeeld", "telefoon": "+31 174 000 000"}],
    }
    # De demo kent geen Row Level Security: voor de klantenapp alleen de eigen orders
    if os.environ.get("DEMO_GEBRUIKER") == "klant@voorbeeld.nl":
        uit["klant_orders"] = [o for o in uit["klant_orders"] if o["klant"] == KV]
    return uit
