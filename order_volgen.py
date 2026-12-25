"""
Meldingen (ntfy) voor gevolgde orders: gestart, leverdatum gewijzigd en gereed.

Draait via de Windows Taakplanner (net als auto_import.py), elke dag om de 10 minuten van 6:00 tot
20:00, met de instellingen uit .streamlit/secrets.toml. Ieders kanaal staat in de database.

Handmatig starten (terminal in VS Code, met .venv actief):
    python order_volgen.py
"""
import datetime as dt
import sys
import tomllib
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.volg_melding import stuur_volg_meldingen  # noqa: E402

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
    try:
        sb = create_client(geheim["SUPABASE_URL"], geheim["SUPABASE_KEY"])
        sb.auth.sign_in_with_password(
            {"email": geheim["BEHEERDER_EMAIL"], "password": geheim["BEHEERDER_WACHTWOORD"]}
        )
        aantal, fouten = stuur_volg_meldingen(sb, geheim)
    except Exception as fout:
        log(f"FOUT: {fout}")
        return 1
    for fout in fouten:
        log(f"FOUT: {fout}")
    log(f"{aantal} melding(en) verstuurd." if aantal else "Geen melding nodig.")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
