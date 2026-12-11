#!/bin/bash
# Snelheidstest: start de app met de nep-database (lege cache), opent een pagina en telt
# de databasevragen. Gebruik: tools/snelheid/meet.sh [pagina]   (bijv. orders; leeg = Dashboard)
# Vergelijk de uitkomst vóór en na een aanpassing (zie Basic-Rules, Speed).
MAP=$(cd "$(dirname "$0")" && pwd)
APP=$(cd "$MAP/../.." && pwd)
WERK=$(mktemp -d)
export NEP_LOG="$WERK/vragen.log"
export NTFY_UIT=1  # nooit echte pushmeldingen vanuit de snelheidstest
mkdir -p "$WERK/.streamlit"
cat > "$WERK/.streamlit/secrets.toml" <<'GEHEIM'
SUPABASE_URL = "https://voorbeeld.invalid"
SUPABASE_KEY = "nep"
BEHEERDER_EMAIL = "beheerder@voorbeeld.nl"
FINANCE_EMAILS = []
GEHEIM
cd "$APP"
HOME="$WERK" PYTHONPATH="$MAP/nep" python -m streamlit run app.py --server.headless true \
  --server.port 8599 > "$WERK/app.log" 2>&1 &
APP_PID=$!
for i in $(seq 1 60); do curl -s localhost:8599/_stcore/health >/dev/null && break; sleep 1; done
if ! curl -s localhost:8599/_stcore/health >/dev/null; then
  echo "De app start niet:"; tail -20 "$WERK/app.log"; kill $APP_PID 2>/dev/null; exit 1
fi
: > "$NEP_LOG"
NODE_PATH=$(npm root -g) node "$MAP/meet.js" "$1"
echo "databasevragen: $(wc -l < "$NEP_LOG")"
awk '{print $2}' "$NEP_LOG" | sort | uniq -c | sort -rn
echo "--- telefoonproef: meegroeiend kader (zoals Streamlit Cloud op een iPhone) ---"
NODE_PATH=$(npm root -g) node "$MAP/kader.js" "$WERK" "$1"
python3 - "$WERK" <<'PY'
# Vergelijkt de rechterrand (alleen achtergrond) vóór en na het meegroeien van het kader
import glob, sys
from PIL import Image, ImageChops, ImageStat
beelden = sorted(glob.glob(sys.argv[1] + "/rand*.png"))
if len(beelden) < 2:
    print("achtergrond: kader groeide niet, niets te vergelijken")
else:
    a, b = Image.open(beelden[0]).convert("RGB"), Image.open(beelden[-1]).convert("RGB")
    verschil = sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3
    print(f"achtergrond verspringt: {'JA' if verschil > 8 else 'nee'} (verschil {verschil:.1f}, onder 8 is goed)")
PY
grep -c Traceback "$WERK/app.log" | sed 's/^/fouten in de app (Traceback): /'
kill $APP_PID
