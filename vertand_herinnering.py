r"""
Herinnering (pushmelding via ntfy) voor bakken die nog op de parkeerplaats vertanden (HALF- en P200-) staan.

Draait via de Windows Taakplanner (net als gereed_herinnering.py) elke werkdag om 7 uur, met de
instellingen uit .streamlit/secrets.toml (NTFY_KANAAL_GEREED, hetzelfde kanaal als de gereed-melding).
Een bak krijgt een melding bij het neerzetten (in de app) en daarna om de 2 dagen een herinnering.
Buiten ma t/m vr 7:00-16:00 stuurt het script niets.

Handmatig starten (terminal in VS Code, met .venv actief):
    python vertand_herinnering.py
"""
import datetime as dt
import sys
import tomllib
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.vertand_melding import NTFY_KANAAL, stuur_herinnering  # noqa: E402
from utils.ntfy import ntfy_instellingen  # noqa: E402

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
    if ntfy_instellingen(geheim, NTFY_KANAAL) is None:
        log(f"FOUT: {NTFY_KANAAL} ontbreekt in secrets.toml.")
        return 1
    try:
        sb = create_client(geheim["SUPABASE_URL"], geheim["SUPABASE_KEY"])
        sb.auth.sign_in_with_password(
            {"email": geheim["BEHEERDER_EMAIL"], "password": geheim["BEHEERDER_WACHTWOORD"]}
        )
    except Exception as fout:
        log(f"FOUT: inloggen bij Supabase mislukt ({fout}).")
        return 1

    try:
        aantal = stuur_herinnering(sb, geheim, dt.datetime.now().astimezone())
    except Exception as fout:
        log(f"FOUT: herinnering niet verstuurd ({fout}).")
        return 1
    log(f"Herinnering verstuurd voor {aantal} plek(ken)." if aantal else "Geen herinnering nodig.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
