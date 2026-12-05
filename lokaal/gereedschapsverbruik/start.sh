#!/bin/sh
# Gereedschapsverbruik starten (Mac/Linux).
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    echo "Eerste keer: programma wordt geinstalleerd, even geduld..."
    python3 -m venv .venv
fi
# Ontbrekende onderdelen bijinstalleren (na een nieuwe versie)
.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt
exec .venv/bin/python -m streamlit run app.py --server.port 8510 --server.headless false
