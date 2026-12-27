#!/bin/bash
# Start de demo-app met verzonnen gegevens. Gebruik: start_demo.sh [poort] [gebruiker] [hoofdbestand]
# De klok staat vast op dinsdag 8 december 2026, 10:15, zodat de plaatjes altijd gelijk zijn.
MAP=$(cd "$(dirname "$0")" && pwd); APP=$(cd "$MAP/../.." && pwd); POORT=${1:-8601}
export PYTHONUSERBASE=$HOME/.local DEMO_GEBRUIKER=${2:-beheerder@voorbeeld.nl} NTFY_UIT=1 TZ=Europe/Amsterdam
HOOFD=${3:-app.py}; WERK=$(mktemp -d); mkdir -p "$WERK/.streamlit"
cat > "$WERK/.streamlit/secrets.toml" <<'G'
SUPABASE_URL = "https://voorbeeld.invalid"
SUPABASE_KEY = "nep"
SUPABASE_SERVICE_KEY = "nep"
BEHEERDER_EMAIL = "beheerder@voorbeeld.nl"
STORING_MELDERS = ["beheerder@voorbeeld.nl", "operator@voorbeeld.nl"]
FINANCE_EMAILS = []
GEREEDSCAP_KOSTEN_EMAILS = []
KLANT_SUPABASE_URL = "https://klanten.invalid"
KLANT_SUPABASE_SERVICE_KEY = "nep"
KLANT_SUPABASE_PUBLISHABLE_KEY = "sb_publishable_nep"
G
cd "$APP"
HOME="$WERK" PYTHONPATH="$MAP/demo:$APP" exec faketime -f '@2026-12-08 10:15:00' \
  python -m streamlit run "$HOOFD" --server.headless true --server.port "$POORT" --browser.gatherUsageStats false --server.fileWatcherType none --client.toolbarMode minimal
