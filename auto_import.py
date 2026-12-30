r"""
Automatisch importeren van de Bemet-exports uit C:\VSC\Data naar Supabase.

Het script herkent elk bestand aan de kopregel en slaat het op zoals de Beheer-pagina:
  OI_INPRO   -> gegevens 'orders' (vervangen) + tabel invoerdatums (blijft staan)
  WB_WEEKBEZ -> gegevens 'weekbezetting' (vervangen)
  AO_TIJDR   -> gegevens 'geproduceerd' (oude weken blijven bewaard)
  LM_MAT     -> gegevens 'voorraad' (vervangen)
  LM_MAT_VERVALLEN -> gegevens 'voorraad_vervallen' (vervangen; herkend aan de bestandsnaam)
  DO_ORDER   -> tabel orderhistorie (bijwerken + toevoegen)
  Inkoop     -> tabel inkoop_levertijden (bijwerken + toevoegen)
  TOTINKOOP_UB_* (uitbesteding: harderij, verzinken; herkend aan de bestandsnaam)
             -> tabel uitbesteding (bijwerken + toevoegen)
  Calc WerkVB (csv, 'WerkVB' in de naam; alleen de nieuwste)
             -> gegevens 'assemblage' en 'assemblage_afgehandeld' (vervangen)

Bestanden die sinds de vorige keer niet veranderd zijn, worden overgeslagen.
Bij de weekbezetting worden ook de routes per order bijgewerkt (gegevens 'routes').
Daarna gaat er een pushmelding (ntfy) naar de leidinggevenden als er nieuwe overgeslagen
stappen zijn (groep F niet gestart in de app); zie utils/overgeslagen_melding.py en
utils/ntfy.py voor de instellingen.

Handmatig starten (terminal in VS Code, met .venv actief):
    python auto_import.py
Alles opnieuw inlezen, ook ongewijzigde bestanden:
    python auto_import.py --alles
"""
import datetime as dt
import json
import sys
import tomllib
import traceback
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.overgeslagen_melding import melding_tekst, nieuwe_bevindingen  # noqa: E402
from utils.ntfy import ntfy_instellingen, verstuur_melding  # noqa: E402
from utils import assemblage, planning_historie  # noqa: E402
from data.bewerkingsplaatsen import juiste_plaats  # noqa: E402
from utils.overgeslagen import (  # noqa: E402
    bereken_overgeslagen,
    lokale_tijd_eenvoudig,
    voeg_routes_samen,
)
from utils.importeren import (  # noqa: E402
    is_uitbesteding_lijst,
    is_vervallen_lijst,
    lees_inkoop,
    lees_lm_mat,
    lees_orderhistorie,
    lees_productieorders,
    lees_uitbesteding,
    lees_tekst,
    lees_tijdregistratie,
    lees_weekbezetting,
    vat_inkoop_samen,
    voeg_weken_samen,
)

DATAMAP = Path(r"C:\VSC\Data")
STANDBESTAND = DATAMAP / "auto_import_stand.json"
LOGBESTAND = DATAMAP / "auto_import.log"
GEMELD_BESTAND = DATAMAP / "overgeslagen_gemeld.json"  # al gemelde overgeslagen stappen
SECRETS = PROJECTMAP / ".streamlit" / "secrets.toml"
STUK = 500  # zoveel regels per keer naar Supabase sturen


# ---------------- Hulpjes ----------------
def log(tekst):
    """Regel met tijd op het scherm én in het logboek zetten."""
    regel = f"{dt.datetime.now():%d-%m-%Y %H:%M:%S}  {tekst}"
    print(regel)
    try:
        with open(LOGBESTAND, "a", encoding="utf-8") as f:
            f.write(regel + "\n")
    except OSError:
        pass


def nu_utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def herken_soort(tekst, bestandsnaam=""):
    """Aan de kopregel zien welk Bemet-bestand dit is (vervallen artikelen: aan de naam)."""
    kop = "\n".join(tekst.splitlines()[:10])
    if "Calculatienummer" in kop and "Tandwielset (TWS)" in kop:
        return "assemblage"
    if "Datum verwacht" in kop and "Productienr" in kop:
        # Zelfde kolommen als de inkoop: uitbesteding nooit als materiaal-inkoop opslaan
        return "uitbesteding" if is_uitbesteding_lijst(bestandsnaam) else "inkoop"
    if "Theoretische StartDatum" in kop:
        return "weekbezetting"
    if "Gewerkte tijd" in kop:
        return "geproduceerd"
    if "ProductieNummer" in kop:
        return "orders"
    if "InProductieDatum" in kop and "Productienummer" in kop:
        return "orderhistorie"
    if "Artikel nummer" in kop:
        # Zelfde kopregel als LM_MAT: nooit de voorraad vervangen door vervallen artikelen
        return "voorraad_vervallen" if is_vervallen_lijst(bestandsnaam) else "voorraad"
    return None


def te_importeren(map_):
    """Alle txt-bestanden en van de Calc WerkVB-exports (csv) alleen de nieuwste: die vervangt de rest."""
    werkvb = [p for p in map_.glob("*.csv") if "werkvb" in p.name.lower()]
    return sorted(map_.glob("*.txt")) + sorted(werkvb, key=lambda p: p.stat().st_mtime_ns)[-1:]


def niet_leeg(lijst, soort):
    """Nooit een lege lijst opslaan: dan is er iets mis met het bestand."""
    if not lijst:
        raise ValueError(f"geen regels gevonden in het {soort}-bestand, niets opgeslagen")


def bewaar_gegevens(sb, naam, data):
    """Zelfde als utils/opslag.py: lijst in tabel gegevens, oude lijst wordt vervangen."""
    sb.table("gegevens").upsert(
        {"naam": naam, "data": data, "bijgewerkt": nu_utc()},
        on_conflict="naam",
    ).execute()


def laad_gegevens(sb, naam):
    antwoord = sb.table("gegevens").select("data").eq("naam", naam).execute()
    return antwoord.data[0]["data"] if antwoord.data else []


def in_stukken(sb, tabel, regels, on_conflict=None):
    """Grote lijsten in stukken van STUK regels opslaan."""
    for begin in range(0, len(regels), STUK):
        stuk = regels[begin:begin + STUK]
        if on_conflict:
            sb.table(tabel).upsert(stuk, on_conflict=on_conflict).execute()
        else:
            sb.table(tabel).upsert(stuk).execute()


# ---------------- Per soort bestand ----------------
def importeer_orders(sb, tekst):
    orders, _ = lees_productieorders(tekst)
    niet_leeg(orders, "OI_INPRO")

    # Datum invoer apart bewaren (blijft altijd staan), zoals op de Beheer-pagina
    invoer = {}
    for o in orders:
        nr = str(o.get("ordernummer") or "").strip()
        datum = str(o.get("invoerdatum") or "")[:10]
        if nr and datum:
            invoer[nr] = {"productienummer": nr, "invoerdatum": datum, "bijgewerkt": nu_utc()}
    in_stukken(sb, "invoerdatums", list(invoer.values()))

    bewaar_gegevens(sb, "orders", orders)
    return f"{len(orders)} orders, datum invoer voor {len(invoer)} orders"


def importeer_weekbezetting(sb, tekst):
    lijst = lees_weekbezetting(tekst)
    niet_leeg(lijst, "WB_WEEKBEZ")
    # Routes per order bijwerken (bewerkingen die klaar zijn blijven bewaard)
    bewaar_gegevens(sb, "routes", voeg_routes_samen(laad_gegevens(sb, "routes"), lijst))
    bewaar_gegevens(sb, "weekbezetting", lijst)
    # Geplande uren per week en machine bewaren (voor belading en planbetrouwbaarheid)
    bewaar_gegevens(sb, planning_historie.NAAM, planning_historie.nieuwe_historie(
        laad_gegevens(sb, planning_historie.NAAM), lijst, planning_historie.huidige_week(), juiste_plaats))
    return f"{len(lijst)} bewerkingen"


def importeer_geproduceerd(sb, tekst):
    nieuw = lees_tijdregistratie(tekst)
    niet_leeg(nieuw, "AO_TIJDR")
    samen = voeg_weken_samen(laad_gegevens(sb, "geproduceerd"), nieuw)
    bewaar_gegevens(sb, "geproduceerd", samen)
    weken = sorted({r["jaarWeek"] for r in nieuw if r["jaarWeek"]})
    return f"{len(nieuw)} regels (weken {', '.join(weken)}), totaal nu {len(samen)}"


def importeer_voorraad(sb, tekst):
    artikelen = lees_lm_mat(tekst)
    niet_leeg(artikelen, "LM_MAT")
    bewaar_gegevens(sb, "voorraad", artikelen)
    return f"{len(artikelen)} artikelen"


def importeer_vervallen(sb, tekst):
    artikelen = lees_lm_mat(tekst)
    niet_leeg(artikelen, "LM_MAT_VERVALLEN")
    bewaar_gegevens(sb, "voorraad_vervallen", artikelen)
    return f"{len(artikelen)} vervallen artikelen"


def importeer_orderhistorie(sb, tekst):
    orders = lees_orderhistorie(tekst)
    niet_leeg(orders, "DO_ORDER")
    nu = nu_utc()
    per_nummer = {}
    for o in orders:
        per_nummer[o["productienummer"]] = {
            "productienummer": o["productienummer"],
            "artikelnummer": o["artikelnummer"],
            "omschrijving": o["omschrijving"],
            "status": o["status"],
            "inproductiedatum": o["inproductiedatum"] or None,
            "productie_gereed": o["productie_gereed"] or None,
            "leverdatum": o["leverdatum"] or None,
            "seriegrootte": o["seriegrootte"],
            "bestelhoeveelheid": o["bestelhoeveelheid"],
            "geproduceerd": o["geproduceerd"],
            "geproduceerd_ja": o["geproduceerd_ja"],
            "bijgewerkt": nu,
        }
    in_stukken(sb, "orderhistorie", list(per_nummer.values()), on_conflict="productienummer")
    return f"{len(per_nummer)} orders"


def importeer_inkoop(sb, tekst):
    regels = lees_inkoop(tekst)
    niet_leeg(regels, "inkoop")
    samen = vat_inkoop_samen(regels)
    nu = nu_utc()
    for r in samen:
        r["bijgewerkt"] = nu
    in_stukken(sb, "inkoop_levertijden", samen, on_conflict="productienummer")
    return f"{len(regels)} inkoopregels, {len(samen)} productieorders"


def importeer_uitbesteding(sb, tekst):
    regels = lees_uitbesteding(tekst)
    niet_leeg(regels, "uitbesteding")
    nu = nu_utc()
    for r in regels:
        r["bijgewerkt"] = nu
    in_stukken(sb, "uitbesteding", regels, on_conflict="sleutel")
    open_aantal = sum(1 for r in regels if r["open"])
    return f"{len(regels)} regels, waarvan {open_aantal} nog niet ontvangen"


def importeer_assemblage(sb, tekst):
    vandaag = dt.date.today()
    orders = assemblage.lees_calculatie_csv(tekst, vandaag)  # geeft zelf een fout als er niets in staat
    afgehandeld = assemblage.lees_afgehandeld(tekst, vandaag)
    niet_leeg(afgehandeld, "Calc WerkVB")
    # Zelfde volgorde als de Beheer-pagina: lukt de eerste niet, dan blijft de planning staan
    bewaar_gegevens(sb, assemblage.NAAM_AFGEHANDELD, afgehandeld)
    bewaar_gegevens(sb, assemblage.NAAM, orders)
    return f"{len(orders)} orderregels, {len(afgehandeld)} afgehandelde regels"


IMPORTEURS = {
    "orders": importeer_orders,
    "weekbezetting": importeer_weekbezetting,
    "geproduceerd": importeer_geproduceerd,
    "voorraad": importeer_voorraad,
    "voorraad_vervallen": importeer_vervallen,
    "orderhistorie": importeer_orderhistorie,
    "inkoop": importeer_inkoop,
    "uitbesteding": importeer_uitbesteding,
    "assemblage": importeer_assemblage,
}


# ---------------- Mail overgeslagen stappen ----------------
def haal_alles(sb, tabel, kolommen):
    """Supabase geeft maximaal 1000 regels per keer: in stukken ophalen."""
    alles, van, stap = [], 0, 1000
    while True:
        data = sb.table(tabel).select(kolommen).order("id").range(van, van + stap - 1).execute().data or []
        alles.extend(data)
        if len(data) < stap:
            return alles
        van += stap


def productie_gereed_datums(sb):
    """Datum 'Productie gereed' (Bemet) per productienummer en basisnummer."""
    uitkomst, van, stap = {}, 0, 1000
    while True:
        data = (
            sb.table("orderhistorie").select("productienummer, productie_gereed")
            .order("productienummer").range(van, van + stap - 1).execute().data or []
        )
        for rij in data:
            nr = str(rij.get("productienummer") or "").strip()
            tekst = str(rij.get("productie_gereed") or "")[:10]
            try:
                datum = dt.datetime.strptime(tekst, "%Y-%m-%d")
            except ValueError:
                continue
            if nr:
                uitkomst.setdefault(nr, datum)
                uitkomst.setdefault(nr.split("/")[0].strip(), datum)
        if len(data) < stap:
            return uitkomst
        van += stap


def melding_overgeslagen(sb, geheim):
    """Nieuwe overgeslagen stappen in één pushmelding (ntfy) naar de leidinggevenden."""
    push = ntfy_instellingen(geheim, "NTFY_KANAAL_OVERGESLAGEN")
    if not push:
        log("Melding overgeslagen stappen: geen NTFY_KANAAL_OVERGESLAGEN in secrets.toml, niet verstuurd")
        return

    kolommen = ("id, productieordernr, artikelnummer, bewerkingsplaats, machine, operator, "
                "gestart_op, gestopt_op")
    try:
        starts = haal_alles(sb, "order_starts", kolommen + ", overgeslagen_reden")
    except Exception:
        starts = haal_alles(sb, "order_starts", kolommen)
    registraties = haal_alles(
        sb, "afkeur_registraties",
        "id, productieordernr, artikelnummer, bewerkingsplaats, machine, operator, gereed, aangemaakt_op",
    )
    routes = voeg_routes_samen(laad_gegevens(sb, "routes"), laad_gegevens(sb, "weekbezetting"))
    bevindingen = bereken_overgeslagen(
        routes, starts, registraties, productie_gereed_datums(sb), lokale_tijd_eenvoudig
    )

    try:
        gemeld = json.loads(GEMELD_BESTAND.read_text(encoding="utf-8"))
        eerste_keer = False
    except (OSError, ValueError):
        gemeld, eerste_keer = [], True

    te_melden, gemeld = nieuwe_bevindingen(bevindingen, gemeld, dt.datetime.now(), eerste_keer)
    if te_melden:
        verstuur_melding(push, *melding_tekst(te_melden))
        log(f"Melding overgeslagen stappen: {len(te_melden)} stap(pen) gemeld")
    else:
        log("Melding overgeslagen stappen: niets nieuws")
    # Pas na een gelukte melding bewaren, zodat een mislukte melding de volgende keer opnieuw gaat
    GEMELD_BESTAND.write_text(json.dumps(sorted(gemeld), indent=0), encoding="utf-8")


# ---------------- Hoofdprogramma ----------------
def main():
    alles = "--alles" in sys.argv
    log("=== Automatisch importeren gestart ===")

    if not DATAMAP.exists():
        log(f"FOUT: map {DATAMAP} bestaat niet.")
        return 1

    try:
        with open(SECRETS, "rb") as f:
            geheim = tomllib.load(f)
    except OSError:
        log(f"FOUT: {SECRETS} niet gevonden.")
        return 1
    except tomllib.TOMLDecodeError as fout:
        log(f"FOUT: {SECRETS} kan niet gelezen worden, schrijffout in het bestand ({fout}).")
        return 1

    wachtwoord = geheim.get("BEHEERDER_WACHTWOORD")
    if not wachtwoord:
        log("FOUT: BEHEERDER_WACHTWOORD ontbreekt in .streamlit/secrets.toml.")
        return 1

    try:
        sb = create_client(geheim["SUPABASE_URL"], geheim["SUPABASE_KEY"])
        sb.auth.sign_in_with_password(
            {"email": geheim["BEHEERDER_EMAIL"], "password": wachtwoord}
        )
    except Exception as fout:
        log(f"FOUT: inloggen bij Supabase mislukt ({fout}).")
        return 1

    try:
        stand = json.loads(STANDBESTAND.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stand = {}

    fouten = 0
    for pad in te_importeren(DATAMAP):
        info = pad.stat()
        kenmerk = f"{info.st_mtime_ns}-{info.st_size}"
        if not alles and stand.get(pad.name) == kenmerk:
            log(f"{pad.name}: niet veranderd, overgeslagen")
            continue
        try:
            tekst = lees_tekst(pad.read_bytes())
            soort = herken_soort(tekst, pad.name)
            if soort is None:
                log(f"{pad.name}: onbekend bestand, overgeslagen")
                continue
            resultaat = IMPORTEURS[soort](sb, tekst)
            stand[pad.name] = kenmerk
            log(f"{pad.name}: {soort} bewaard - {resultaat}")
        except Exception as fout:
            fouten += 1
            log(f"{pad.name}: FOUT - {fout}")

    try:
        STANDBESTAND.write_text(json.dumps(stand, indent=2), encoding="utf-8")
    except OSError as fout:
        log(f"Let op: stand niet bewaard ({fout})")

    try:
        melding_overgeslagen(sb, geheim)
    except Exception as fout:
        fouten += 1
        log(f"Melding overgeslagen stappen: FOUT - {fout}")

    try:
        sb.auth.sign_out()
    except Exception:
        pass

    log(f"=== Klaar ({fouten} fout(en)) ===")
    return 1 if fouten else 0


def start():
    """main() starten; een onverwachte fout komt met de details in het logboek."""
    try:
        return main()
    except BaseException as fout:
        if isinstance(fout, SystemExit):
            raise
        log(f"FOUT: onverwacht gestopt ({fout!r})")
        for regel in traceback.format_exc().splitlines():
            log("    " + regel)
        return 1


if __name__ == "__main__":
    sys.exit(start())