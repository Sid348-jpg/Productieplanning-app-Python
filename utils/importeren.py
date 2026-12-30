# Leest de exportbestanden uit Bemet (txt) en maakt er lijsten van.
import re


def lees_tekst(inhoud):
    """Bytes van een geüpload bestand omzetten naar tekst (UTF-16, UTF-8 of Windows)."""
    if inhoud[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return inhoud.decode("utf-16")
    try:
        return inhoud.decode("utf-8-sig")
    except UnicodeDecodeError:
        return inhoud.decode("cp1252")


def naar_getal(tekst):
    """'26,8889' -> 26.8889; lukt het niet: 0."""
    try:
        return float(str(tekst).strip().replace(",", "."))
    except ValueError:
        return 0.0


def getal_tekst(getal, decimalen=1):
    """12.5 -> '12,5'."""
    return f"{getal:.{decimalen}f}".replace(".", ",")


def knip_vaste_kolommen(tekst, kolommen, getal_velden, bestandsnaam):
    """
    Bestanden met kolommen op vaste plekken: we knippen op basis van de kopregel.
    kolommen = lijst van (veldnaam, kolomnaam in de kopregel).
    Elke kolom loopt tot het begin van de volgende kolom in de lijst.
    """
    regels = tekst.splitlines()
    kop = regels[0] if regels else ""

    posities = [kop.find(naam) for _, naam in kolommen]
    if any(p < 0 for p in posities):
        ontbreekt = [naam for (_, naam), p in zip(kolommen, posities) if p < 0]
        raise ValueError(
            f"Dit lijkt geen {bestandsnaam}-bestand: kolomnamen niet gevonden "
            f"({', '.join(ontbreekt)})."
        )

    lijst = []
    for regel in regels[1:]:
        if not regel.strip():
            continue
        rij = {}
        for i, (veld, _) in enumerate(kolommen):
            einde = posities[i + 1] if i + 1 < len(posities) else None
            waarde = regel[posities[i]:einde].strip()
            rij[veld] = naar_getal(waarde) if veld in getal_velden else waarde
        lijst.append(rij)
    return lijst


def knip_losse_kolommen(tekst, kolommen, getal_velden, bestandsnaam):
    """
    Zoals knip_vaste_kolommen, maar per veld een eigen begin- en eindkolom.
    kolommen = lijst van (veldnaam, kolom waar het begint, kolom waar het eindigt).
    """
    regels = tekst.splitlines()
    kop = regels[0] if regels else ""

    benodigd = {naam for _, van, tot in kolommen for naam in (van, tot)}
    ontbreekt = [naam for naam in benodigd if kop.find(naam) < 0]
    if ontbreekt:
        raise ValueError(
            f"Dit lijkt geen {bestandsnaam}-bestand: kolomnamen niet gevonden "
            f"({', '.join(sorted(ontbreekt))})."
        )

    lijst = []
    for regel in regels[1:]:
        if not regel.strip():
            continue
        rij = {}
        for veld, van, tot in kolommen:
            waarde = regel[kop.find(van):kop.find(tot)].strip()
            rij[veld] = naar_getal(waarde) if veld in getal_velden else waarde
        lijst.append(rij)
    return lijst


def knip_op_kopregel(tekst, herken_kolom, bestandsnaam):
    """
    Zoekt de kopregel (de regel met herken_kolom erin) en knipt elke regel op de plekken
    waar de kolomnamen beginnen. Kolomnamen mogen één spatie bevatten (bijv. 'Datum nodig').
    Geeft (lijst met rijen als woordenboek, lijst met kolomnamen).
    """
    regels = tekst.splitlines()
    kop_index = next((i for i, r in enumerate(regels) if herken_kolom in r), -1)
    if kop_index < 0:
        raise ValueError(
            f"Dit lijkt geen {bestandsnaam}-bestand: kolom '{herken_kolom}' niet gevonden."
        )

    kolommen = [(m.group(0), m.start()) for m in re.finditer(r"\S+(?: \S+)*", regels[kop_index])]

    rijen = []
    for regel in regels[kop_index + 1:]:
        if not regel.strip():
            continue
        rij = {}
        for i, (naam, start) in enumerate(kolommen):
            einde = kolommen[i + 1][1] if i + 1 < len(kolommen) else len(regel)
            rij[naam] = regel[start:einde].strip()
        rijen.append(rij)
    return rijen, [naam for naam, _ in kolommen]


def bedrag_naar_getal(tekst):
    """'€ 1.234,50' -> 1234.5 (punten zijn duizendtallen)."""
    schoon = re.sub(r"[€\s.]", "", str(tekst or "")).replace(",", ".")
    try:
        return float(schoon)
    except ValueError:
        return 0.0


def datum_naar_iso(tekst):
    """'19-06-2026' -> '2026-06-19'; lukt het niet: ''."""
    m = re.search(r"(\d{2})-(\d{2})-(\d{4})", str(tekst or ""))
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def heel_getal_tekst(getal):
    """800.0 -> '800', 12.5 -> '12.5' (zoals JavaScript het schrijft)."""
    return str(int(getal)) if float(getal).is_integer() else str(getal)


# ---------------- WB_WEEKBEZ.txt (weekbezettingslijst) ----------------
WEEKBEZETTING_KOLOMMEN = [
    ("status", "Status"),
    ("projectnummer", "Projectnummer"),
    ("klant", "Klantnaam"),
    ("productienummer", "Productienummer"),
    ("artikel", "Artikelnummer"),
    ("omschrijving", "Omschrijving"),
    ("startTheoretisch", "Theoretische StartDatum"),
    ("levDat", "LevDat"),
    ("startVolgend", "Startdatum volgend"),
    ("uren", "Uren"),
    ("seriegrootte", "Seriegrootte"),
    ("plaats", "Bewerkingsplaats"),
    ("cyclustijd", "Cyclustijd"),
    ("doorlooptijd", "Doorlooptijd"),
    ("insteltijd", "Insteltijd"),
    ("week", "Weeknummer"),
]
WEEKBEZETTING_GETALLEN = ["uren", "seriegrootte", "cyclustijd", "doorlooptijd", "insteltijd"]


def lees_weekbezetting(tekst):
    return knip_vaste_kolommen(
        tekst, WEEKBEZETTING_KOLOMMEN, WEEKBEZETTING_GETALLEN, "WB_WEEKBEZ"
    )


# ---------------- AO_TIJDR.txt (geproduceerde uren) ----------------
TIJDREGISTRATIE_KOLOMMEN = [
    ("mannummer", "Mannummer", "Naam"),
    ("naam", "Naam", "Klokreden"),
    ("bewerkingsplaats", "Bewerkingsplaats", "AO_PLANPLACE"),
    ("jaarWeek", "Jaar-Wk", "Datum"),
    ("datum", "Datum", "Starttijd"),
    ("uren", "Gewerkte tijd", "Uursoort"),
    ("calculatienummer", "Calculatienummer", "Projectnummer"),
]


def lees_tijdregistratie(tekst):
    return knip_losse_kolommen(tekst, TIJDREGISTRATIE_KOLOMMEN, ["uren"], "AO_TIJDR")


def voeg_weken_samen(oud, nieuw):
    """Oude weken blijven bewaard; weken die in het nieuwe bestand staan worden vervangen."""
    nieuwe_weken = {r["jaarWeek"] for r in nieuw}
    bewaard = [r for r in (oud or []) if r.get("jaarWeek") not in nieuwe_weken]
    return bewaard + nieuw


# ---------------- OI_INPRO.txt (productieorders) ----------------
STATUS_NAMEN = {
    "1": "Bezig met invoer",
    "2": "Calculatie wacht op afronding",
    "3": "Offertebrief gemaakt",
    "4": "Offerte meenemen in overzicht",
    "5": "Orderbevestiging gemaakt",
    "6": "Vrijgegeven voor productie",
    "7": "In productie gegeven",
    "8": "Productiepapieren geprint",
    "9": "Intern gereed/Exped.",
    "A": "Nalevering verzorgen",
    "B": "Deelfactuur/nalevering",
    "C": "Afgesproken deellevering",
    "D": "Verzending compleet",
    "E": "Compleet gefactureerd",
    "F": "Beveiligd",
    "H": "Klaarzetten voor historie",
    "I": "Indirect",
    "X": "Productie afgesloten",
}

AFGEROND = ["9", "A", "B", "C", "D", "E", "F", "H", "I", "X"]


def lees_productieorders(tekst):
    """
    Geeft (lijst met open productieorders, naam van de invoerdatum-kolom of None).
    Afgeronde orders (status 9 t/m X) worden weggelaten.
    """
    rijen, kolomnamen = knip_op_kopregel(tekst, "ProductieNummer", "OI_INPRO")

    # Kolom met de invoerdatum zoeken (bijv. 'Datum invoer' of 'Invoerdatum')
    invoer_kolom = next((naam for naam in kolomnamen if "invoer" in naam.lower()), None)

    return productieorders_uit_rijen(rijen, invoer_kolom), invoer_kolom


def productieorders_uit_rijen(rijen, invoer_kolom):
    """Rijen met de kolomnamen van OI_INPRO -> open productieorders."""
    orders = []
    for rij in rijen:
        besteld = bedrag_naar_getal(rij.get("Bestelhoeveelheid"))
        gereed = bedrag_naar_getal(rij.get("Gereed"))
        statuscode = rij.get("Status", "")
        order = {
            "ordernummer": rij.get("ProductieNummer", ""),
            "klant": "-",
            "artikelnummer": rij.get("Artikelnummer", ""),
            "omschrijving": rij.get("Omschrijving", ""),
            "aantal": max(besteld - gereed, 0),
            "leverdatum": datum_naar_iso(rij.get("Leverdatum") or rij.get("Datum nodig")),
            "invoerdatum": datum_naar_iso(rij.get(invoer_kolom)) if invoer_kolom else "",
            "statuscode": statuscode,
            "status": STATUS_NAMEN.get(statuscode, statuscode),
            "productiestatus": f"{heel_getal_tekst(gereed)} van {heel_getal_tekst(besteld)} gereed",
        }
        if order["ordernummer"] and order["artikelnummer"] and statuscode not in AFGEROND:
            orders.append(order)
    return orders


# ---------------- LM_MAT.txt (voorraad en prijzen) ----------------
def lees_lm_mat(tekst):
    """Geeft een lijst met artikelen: voorraad, reserveringen, minimum en prijzen."""
    rijen, _ = knip_op_kopregel(tekst, "Artikel nummer", "LM_MAT")
    return lm_mat_uit_rijen(rijen)


def lm_mat_uit_rijen(rijen):
    """Rijen met de kolomnamen van LM_MAT -> artikelen."""
    artikelen = []
    for rij in rijen:
        artikel = {
            "artikelnummer": rij.get("Artikel nummer", ""),
            "omschrijving": rij.get("Artikel Omschrijving", ""),
            "voorraad": bedrag_naar_getal(rij.get("Voorraad")),
            "reserveringen": bedrag_naar_getal(rij.get("Reserveringen")),
            "minimum": bedrag_naar_getal(rij.get("Min.Voorr")),
            "kostprijs": bedrag_naar_getal(rij.get("Kostprijs")),
            "verkoopprijs": bedrag_naar_getal(rij.get("Verkoopprijs")),
        }
        if artikel["artikelnummer"]:
            artikelen.append(artikel)
    return artikelen


def is_vervallen_lijst(bestandsnaam):
    """
    LM_MAT_VERVALLEN.txt heeft dezelfde kolommen als LM_MAT.txt, maar bevat
    vervallen artikelen. Alleen de bestandsnaam laat het verschil zien.
    """
    return "VERVALLEN" in str(bestandsnaam or "").upper()


# ---------------- DO_ORDER.txt (orderhistorie) ----------------
# Alleen artikelen die met deze letters beginnen worden ingelezen (zelfde als het filter in Bemet).
# Meer groepen erbij? Zet ze erbij, bijvoorbeeld: ("F", "P", "SP")
BEWAREN_BEGINT_MET = ("F", "P")


def artikel_bewaren(artikelnummer):
    """True als het artikelnummer begint met een van de letters in BEWAREN_BEGINT_MET."""
    return str(artikelnummer or "").strip().upper().startswith(BEWAREN_BEGINT_MET)


def lees_orderhistorie(tekst):
    """
    Alle productieorders uit DO_ORDER (ook afgeronde), zonder klantnaam.
    'geproduceerd_ja' = afgeronde status (9 t/m X) én er is echt iets geproduceerd.
    Alleen artikelen uit BEWAREN_BEGINT_MET (F en P) worden ingelezen.
    """
    rijen, _ = knip_op_kopregel(tekst, "Productienummer", "DO_ORDER")
    return orderhistorie_uit_rijen(rijen)


def orderhistorie_uit_rijen(rijen):
    """Rijen met de kolomnamen van DO_ORDER -> orders voor de orderhistorie."""
    orders = []
    for rij in rijen:
        status = rij.get("Status", "")
        geproduceerd = bedrag_naar_getal(rij.get("Geproduceerd"))
        order = {
            "productienummer": rij.get("Productienummer", ""),
            "artikelnummer": rij.get("Artikelnummer", ""),
            "omschrijving": rij.get("Omschrijving", ""),
            "status": status,
            "inproductiedatum": datum_naar_iso(rij.get("InProductieDatum")),
            "productie_gereed": datum_naar_iso(rij.get("Productie gereed")),
            "leverdatum": datum_naar_iso(rij.get("Leverdatum")),
            "seriegrootte": bedrag_naar_getal(rij.get("Seriegrootte")),
            "bestelhoeveelheid": bedrag_naar_getal(rij.get("BestelHoeveelheid")),
            "geproduceerd": geproduceerd,
            "geproduceerd_ja": status in AFGEROND and geproduceerd > 0,
        }
        if not artikel_bewaren(order["artikelnummer"]):
            continue
        if order["productienummer"] and order["artikelnummer"]:
            orders.append(order)
    return orders


def voeg_orders_samen(oud, nieuw):
    """Bekende orders bijwerken, nieuwe toevoegen, oude bewaren (sleutel: productienummer)."""
    per_nummer = {r.get("productienummer"): r for r in (oud or [])}
    for r in nieuw:
        per_nummer[r["productienummer"]] = r
    return list(per_nummer.values())


# ---------------- Inkoopbestand (levertijden materiaal) ----------------
def basis_productienummer(nummer):
    """'33285996/001' -> '33285996'; '33284192' blijft '33284192'."""
    return str(nummer or "").strip().split("/")[0].strip()


# 3012 = harderij, 3070 = verzinken
UITBESTEDING_KOSTENSOORTEN = ("3012", "3070")


def lees_inkoop(tekst):
    """
    Alle inkoopregels mét een productienummer.
    Regels zonder productienummer (materiaal voor de voorraad) worden overgeslagen.
    """
    rijen, _ = knip_op_kopregel(tekst, "Datum verwacht", "inkoop")
    return inkoop_uit_rijen(rijen)


def inkoop_uit_rijen(rijen):
    """Rijen met de kolomnamen van TOTINKOOP -> materiaalregels."""
    regels = []
    for rij in rijen:
        nummer = basis_productienummer(rij.get("Productienr"))
        if not nummer:
            continue
        if str(rij.get("Kostensoort", "")).strip() in UITBESTEDING_KOSTENSOORTEN:
            continue  # uitbesteed werk (harden, verzinken) is geen materiaal, zie lees_uitbesteding
        regels.append(
            {
                "productienummer": nummer,
                "inkoopnummer": rij.get("Ink.nr.", ""),
                "omschrijving": rij.get("Omschrijving", ""),
                "ingevoerd": datum_naar_iso(rij.get("Datum ingevoerd")),
                "verwacht": datum_naar_iso(rij.get("Datum verwacht")),
                "ontvangen": datum_naar_iso(rij.get("Datum ontvangen")),
                "leverancier": rij.get("Leverancier", ""),
            }
        )
    return regels


def vat_inkoop_samen(regels):
    """
    Eén regel per productienummer:
    - inkoop_besteld = vroegste Datum ingevoerd (einde aanmaken/inkoop)
    - verwacht       = laatste Datum verwacht
    - ontvangen      = laatste Datum ontvangen (leeg als nog niet alles binnen is)
    - materiaal_klaar = per regel Datum verwacht, of Datum ontvangen als die later is;
                        daarvan de laatste (pas dan is al het materiaal er)
    Datums zijn teksten als '2026-10-06'; die kun je gewoon vergelijken.
    """
    per_nummer = {}
    for r in regels:
        per_nummer.setdefault(r["productienummer"], []).append(r)

    samen = []
    for nummer, lijst in per_nummer.items():
        ingevoerd = [r["ingevoerd"] for r in lijst if r["ingevoerd"]]
        verwacht = [r["verwacht"] for r in lijst if r["verwacht"]]
        ontvangen = [r["ontvangen"] for r in lijst if r["ontvangen"]]
        alles_binnen = len(ontvangen) == len(lijst)

        klaar = []
        for r in lijst:
            kandidaten = [d for d in (r["verwacht"], r["ontvangen"]) if d]
            if kandidaten:
                klaar.append(max(kandidaten))

        leveranciers = sorted({r["leverancier"] for r in lijst if r["leverancier"]})

        samen.append(
            {
                "productienummer": nummer,
                "inkoop_besteld": min(ingevoerd) if ingevoerd else None,
                "verwacht": max(verwacht) if verwacht else None,
                "ontvangen": max(ontvangen) if ontvangen and alles_binnen else None,
                "materiaal_klaar": max(klaar) if klaar else None,
                "leverancier": ", ".join(leveranciers),
                "aantal_regels": len(lijst),
            }
        )
    return samen


def is_uitbesteding_lijst(bestandsnaam):
    """TOTINKOOP_UB_IH.txt / TOTINKOOP_UB_B.txt: zelfde kolommen als de inkoop, maar uitbesteding."""
    return "_UB" in str(bestandsnaam or "").upper()


def bewerking_van(omschrijving):
    """'Inductie harden 57HRC' / 'Inzetharden 0,3mm' -> 'Harderij'; '... verzinken' -> 'Verzinken'."""
    tekst = str(omschrijving or "").lower()
    if "verzink" in tekst:
        return "Verzinken"
    if "hard" in tekst:
        return "Harderij"
    return "Overig"


def lees_uitbesteding(tekst):
    """
    Uitbestede bewerkingen (kostensoort 3012 of 3070) uit TOTINKOOP_UB_*.txt, één regel per
    inkoopregel met een productienummer. Prijzen worden bewust niet bewaard (financiële gegevens).
    'open' = nog niet (volledig) ontvangen.
    """
    rijen, _ = knip_op_kopregel(tekst, "Datum verwacht", "uitbesteding")
    return uitbesteding_uit_rijen(rijen)


def uitbesteding_uit_rijen(rijen):
    """Rijen met de kolomnamen van TOTINKOOP_UB -> uitbestede regels."""
    regels = {}
    for rij in rijen:
        nummer = basis_productienummer(rij.get("Productienr"))
        if not nummer:
            continue
        soort = str(rij.get("Kostensoort", "")).strip()
        if soort and soort not in UITBESTEDING_KOSTENSOORTEN:
            continue
        inkoopnummer = rij.get("Ink.nr.", "")
        omschrijving = rij.get("Omschrijving", "")
        # Sleutel zonder inkoopnummer: een regel die nog niet besteld is heeft dat nummer nog niet
        # en blijft zo dezelfde regel als hij later besteld wordt.
        sleutel, teller = f"{nummer}|{omschrijving}", 1
        while sleutel in regels:
            teller += 1
            sleutel = f"{nummer}|{omschrijving}|{teller}"
        regels[sleutel] = {
            "sleutel": sleutel,
            "productienummer": nummer,
            "inkoopnummer": inkoopnummer,
            "bewerking": bewerking_van(omschrijving),
            "omschrijving": omschrijving,
            "leverancier": rij.get("Leverancier", ""),
            "besteld": datum_naar_iso(rij.get("Datum ingevoerd")) or None,
            "verwacht": datum_naar_iso(rij.get("Datum verwacht")) or None,
            "ontvangen": datum_naar_iso(rij.get("Datum ontvangen")) or None,
            "aantal": naar_getal(rij.get("Bestelhoeveelheid")),
            "aantal_ontvangen": naar_getal(rij.get("Ontv.Hvh")),
            "besteld_ja": str(rij.get("Besteld", "")).strip().upper() == "J",
            "open": str(rij.get("Ontvangen", "")).strip().upper() != "J",
        }
    return list(regels.values())
