r"""
Dagelijkse mail (en sms / pushmelding) bij het wekelijks onderhoud: voor elke machine die op ROOD staat
en waar nog niemand 'Monteur ingezet' heeft gemeld.

Draait elke ochtend via de Windows Taakplanner (net als auto_import.py), met
de instellingen uit .streamlit/secrets.toml (SMTP_... en ONDERHOUD_MAIL_ONTVANGERS,
voor de sms CM_PRODUCTTOKEN en SMS_ONTVANGERS_ONDERHOUD, voor de pushmelding
NTFY_KANAAL_ONDERHOUD).
Een machine krijgt hooguit één melding per dag, ook als de app al een mail stuurde.

Handmatig starten (terminal in VS Code, met .venv actief):
    python onderhoud_herinnering.py
"""
import datetime as dt
import sys
import tomllib
from pathlib import Path

PROJECTMAP = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECTMAP))

from supabase import create_client  # noqa: E402

from utils.onderhoud_mail import dagelijkse_herinneringen, melding_ingesteld  # noqa: E402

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
    if not melding_ingesteld(geheim):
        log("FOUT: geen mail-, sms- of pushmelding-instellingen (SMTP_... en "
            "ONDERHOUD_MAIL_ONTVANGERS, CM_PRODUCTTOKEN en SMS_ONTVANGERS_ONDERHOUD, "
            "of NTFY_KANAAL_ONDERHOUD).")
        return 1
    try:
        sb = create_client(geheim["SUPABASE_URL"], geheim["SUPABASE_KEY"])
        sb.auth.sign_in_with_password(
            {"email": geheim["BEHEERDER_EMAIL"], "password": geheim["BEHEERDER_WACHTWOORD"]}
        )
    except Exception as fout:
        log(f"FOUT: inloggen bij Supabase mislukt ({fout}).")
        return 1

    aantal, fouten = dagelijkse_herinneringen(sb, geheim, dt.date.today())
    log(f"{aantal} herinnering(en) verstuurd.")
    for fout in fouten:
        log(f"FOUT: {fout}")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
