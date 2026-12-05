@echo off
rem Gereedschapsverbruik starten (Windows). Dubbelklik op dit bestand.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Eerste keer: programma wordt geinstalleerd, even geduld...
    python -m venv .venv || (echo Python niet gevonden. Installeer Python van python.org & pause & exit /b 1)
)
rem Ontbrekende onderdelen bijinstalleren (na een nieuwe versie)
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8510 --server.headless false
pause
