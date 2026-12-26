"""
Orders van uitgenodigde klanten doorgeven aan de aparte database van de klantenapp, en de verkoop een
pushmelding (ntfy) sturen als er een gewijzigde leverdatum op goedkeuring wacht.

Draait via de Windows Taakplanner, elke dag om de 10 minuten van 6:00 tot 20:00. Leest de productieplanning en
schrijft alleen in de klantendatabase. Nodig in .streamlit/secrets.toml, naast de bestaande sleutels:
KLANT_SUPABASE_URL en KLANT_SUPABASE_SERVICE_KEY.

Handmatig starten (terminal in VS Code, met .venv actief):
    python klant_doorgeven.py
"""
import datetime as dt
import sys
import tomllib
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.klant_orders import geef_door  # noqa: E402
from utils.klant_toegang import stuur_voorstel_meldingen  # noqa: E402

SECRETS = PROJECTMAP / ".streamlit" / "secrets.toml"


def log(tekst):
    print(f"{dt.datetime.now():%d-%m-%Y %H:%M} {tekst}")


def main():
    try:
        with open(SECRETS, "rb") as f:
            geheim = tomllib.load(f)
    except OSError:
        log(f"FOUT: {SECRETS} niet gevonden.")
        return 1
    if not (geheim.get("KLANT_SUPABASE_URL") and geheim.get("KLANT_SUPABASE_SERVICE_KEY")):
        log("FOUT: KLANT_SUPABASE_URL of KLANT_SUPABASE_SERVICE_KEY staat niet in de secrets.")
        return 1
    if geheim["KLANT_SUPABASE_URL"].rstrip("/") == geheim["SUPABASE_URL"].rstrip("/"):
        log("FOUT: de klantendatabase moet een ander Supabase-project zijn dan de productieplanning.")
        return 1
    try:
        planning = create_client(geheim["SUPABASE_URL"], geheim["SUPABASE_KEY"])
        planning.auth.sign_in_with_password(
            {"email": geheim["BEHEERDER_EMAIL"], "password": geheim["BEHEERDER_WACHTWOORD"]}
        )
        klantendb = create_client(geheim["KLANT_SUPABASE_URL"], geheim["KLANT_SUPABASE_SERVICE_KEY"])
        aantal = geef_door(planning, klantendb)
        log(f"{aantal} order(s) bijgewerkt in de klantenapp.")
        verstuurd, fouten = stuur_voorstel_meldingen(planning, klantendb, geheim)
    except Exception as fout:
        log(f"FOUT: {fout}")
        return 1
    for fout in fouten:
        log(f"FOUT: {fout}")
    if verstuurd:
        log(f"{verstuurd} melding(en) over leverdatums verstuurd.")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
