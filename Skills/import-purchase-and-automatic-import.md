NAME:          Import purchase data and automatic import
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built; purchase data used in the PCE (see TO VERIFY)

GOAL:
1. Bring all Bemet exports into the app without clicking through the
   Beheer page: a script on the administrator's PC reads every txt file
   in C:\VSC\Data and stores it in Supabase.
2. Bring the purchase lines per production order into the app, so the
   PCE can use the real date the material was ready instead of a fixed
   preparation time.

USERS:
- Administrator: puts the Bemet exports in C:\VSC\Data and runs the
  script (by hand or scheduled)
- Colleagues: see the result in the PCE

HOW IT WORKS:
1. The administrator saves the Bemet exports (OI_INPRO, WB_WEEKBEZ,
   AO_TIJDR, LM_MAT, DO_ORDER and the purchase file) as txt in
   C:\VSC\Data.
2. The administrator runs, in the VS Code terminal with .venv active:
   python auto_import.py          (only changed files)
   python auto_import.py --alles  (all files again)
3. The script recognizes each file by its header line and stores it in
   the same way as the Beheer page.
4. Files that have not changed since the last run are skipped.
5. Every step is written to the screen and to the log file.

INPUT:
- txt files in C:\VSC\Data
- Purchase file: columns Productienr, Ink.nr., Omschrijving,
  Datum ingevoerd, Datum verwacht, Datum ontvangen, Leverancier
- Keys: .streamlit/secrets.toml

OUTPUT:
- OI_INPRO   -> gegevens "orders" (replaced) + table "invoerdatums"
- WB_WEEKBEZ -> gegevens "weekbezetting" (replaced)
- AO_TIJDR   -> gegevens "geproduceerd" (old weeks kept)
- LM_MAT     -> gegevens "voorraad" (replaced)
- DO_ORDER   -> table "orderhistorie" (update + add)
- Purchase   -> table "inkoop_levertijden" (update + add), one row per
  production order: inkoop_besteld, verwacht, ontvangen,
  materiaal_klaar, leverancier, aantal_regels
- Used by: PCE calculation (preparation)

RULES:         see Rules/import-purchase-and-automatic-import.md

TECHNICAL:
- Script: auto_import.py
- Reading and merging: utils/importeren.py (lees_inkoop,
  vat_inkoop_samen and the readers of the other imports)
- State of the last run: C:\VSC\Data\auto_import_stand.json
- Log: C:\VSC\Data\auto_import.log

FILES:
- auto_import.py           (the automatic import)
- utils/importeren.py      (reading the files)
- utils/pce.py             (inkoopdatums, voorbereiding_uit_inkoop)

TESTED:
- Automatic import of all file types (local)

TO VERIFY:
- PCE preparation with real purchase data in the app.
