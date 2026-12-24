r"""
Pushmelding (ntfy) met de orders die de assemblage op "klaar" heeft gezet (GW en THG).

Draait via de Windows Taakplanner (net als auto_import.py) op maandag, dinsdag en donderdag om
8:30 en 15:30, met de instellingen uit .streamlit/secrets.toml (NTFY_KANAAL_ASSEMBLAGE).
Elke order wordt één keer gemeld; wat al gemeld is staat in C:\VSC\Data\assemblage_gemeld.json.
Op andere dagen en buiten 8:00-18:00 stuurt het script niets.

Handmatig starten (terminal in VS Code, met .venv actief):
    python assemblage_herinnering.py
"""
import datetime as dt
import json
import sys
import tomllib
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.assemblage_melding import NTFY_KANAAL, stuur_klaar_melding  # noqa: E402
from utils.ntfy import ntfy_instellingen  # noqa: E402

SECRETS = PROJECTMAP / ".streamlit" / "secrets.toml"
GEMELD_BESTAND = Path(r"C:\VSC\Data") / "assemblage_gemeld.json"  # al gemelde orders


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
        gemeld = set(json.loads(GEMELD_BESTAND.read_text(encoding="utf-8")))
    except FileNotFoundError:
        gemeld = set()
    except (OSError, ValueError) as fout:
        log(f"FOUT: {GEMELD_BESTAND} niet te lezen ({fout}).")
        return 1
    try:
        aantal, bewaren = stuur_klaar_melding(sb, geheim, dt.datetime.now().astimezone(), gemeld)
        if bewaren is not None:  # pas opslaan als de melding verstuurd is
            GEMELD_BESTAND.parent.mkdir(parents=True, exist_ok=True)
            GEMELD_BESTAND.write_text(json.dumps(sorted(bewaren)), encoding="utf-8")
    except Exception as fout:
        log(f"FOUT: melding niet verstuurd ({fout}).")
        return 1
    log(f"Melding verstuurd voor {aantal} order(s)." if aantal else "Geen melding nodig.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
