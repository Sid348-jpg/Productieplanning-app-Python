r"""
Automatisch importeren van de Bemet-exports uit C:\VSC\Data naar Supabase.

Het script herkent elk txt-bestand aan de kopregel en slaat het op zoals de Beheer-pagina:
  OI_INPRO   -> gegevens 'orders' (vervangen) + tabel invoerdatums (blijft staan)
  WB_WEEKBEZ -> gegevens 'weekbezetting' (vervangen)
  AO_TIJDR   -> gegevens 'geproduceerd' (oude weken blijven bewaard)
  LM_MAT     -> gegevens 'voorraad' (vervangen)
  LM_MAT_VERVALLEN -> gegevens 'voorraad_vervallen' (vervangen; herkend aan de bestandsnaam)
  DO_ORDER   -> tabel orderhistorie (bijwerken + toevoegen)
  Inkoop     -> tabel inkoop_levertijden (bijwerken + toevoegen)

Bestanden die sinds de vorige keer niet veranderd zijn, worden overgeslagen.

Handmatig starten (terminal in VS Code, met .venv actief):
    python auto_import.py
Alles opnieuw inlezen, ook ongewijzigde bestanden:
    python auto_import.py --alles
"""
import datetime as dt
import json
import sys
import tomllib
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.importeren import (  # noqa: E402
    is_vervallen_lijst,
    lees_inkoop,
    lees_lm_mat,
    lees_orderhistorie,
    lees_productieorders,
    lees_tekst,
    lees_tijdregistratie,
    lees_weekbezetting,
    vat_inkoop_samen,
    voeg_weken_samen,
)

DATAMAP = Path(r"C:\VSC\Data")
STANDBESTAND = DATAMAP / "auto_import_stand.json"
LOGBESTAND = DATAMAP / "auto_import.log"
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
    if "Datum verwacht" in kop and "Productienr" in kop:
        return "inkoop"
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
    bewaar_gegevens(sb, "weekbezetting", lijst)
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


IMPORTEURS = {
    "orders": importeer_orders,
    "weekbezetting": importeer_weekbezetting,
    "geproduceerd": importeer_geproduceerd,
    "voorraad": importeer_voorraad,
    "voorraad_vervallen": importeer_vervallen,
    "orderhistorie": importeer_orderhistorie,
    "inkoop": importeer_inkoop,
}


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
    for pad in sorted(DATAMAP.glob("*.txt")):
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
        sb.auth.sign_out()
    except Exception:
        pass

    log(f"=== Klaar ({fouten} fout(en)) ===")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())