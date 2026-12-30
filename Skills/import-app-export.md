NAME:          Import everything from one report (APP_EXPORT)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit
STATUS:        Built, in trial mode (PROEF); not switched on yet

GOAL:
Replace the separate Bemet exports (about ten files) by one Bemet
report with one file, so that only one export has to be made.

USERS:
- Administrator: makes the file in Bemet and reads the log
- Colleague: sees the same pages as with the separate exports

HOW IT WORKS:
1. In Bemet: press Verversen, then export the report APP_EXPORT to
   C:\VSC\Data\APP_EXPORT.xlsx (see tools/bemet_rapport/opzet.md).
2. auto_import.py (every morning) picks it up next to the txt files and
   skips it when it has not changed. Other xlsx files are ignored.
3. The whole file is read and checked first. On an error nothing from
   this file is stored and the log says why.
4. Trial mode (APP_EXPORT_STAND = "PROEF" in auto_import.py): nothing
   from this file is stored. The log shows per part the counts and the
   differences with the separate files in the same folder (numbers and
   field names only, no customer names, prices or staff names). The txt
   files are imported as before.
5. Real mode (APP_EXPORT_STAND = "ECHT"): the file is stored with the
   same steps as the separate files (including routes, planned hours,
   order history, purchasing and outsourcing), and the txt files it
   replaces are skipped.

SWITCHING FROM PROEF TO ECHT:
1. Run both side by side for about a week and check the log.
2. In auto_import.py set APP_EXPORT_STAND = "ECHT" (main folder, where
   the morning import runs). The same file is then stored once more.
3. Stop making the txt exports. Calc WerkVB is still needed for the
   assembly planning (APP_EXPORT_ASSEMBLAGE = False).
Back to the old way: set APP_EXPORT_STAND = "PROEF" again and make
fresh txt exports (the ones skipped in real mode are not read later).
In real mode the file is refused when a txt export it replaces is more
than a day newer, or when orders, weekly load or stock are less than
half of what the app holds now.

INPUT:
- APP_EXPORT.xlsx: five parts (ORDER, BEWERKING, UREN, ARTIKEL,
  INKOOP), no header row
- The stored list of obsolete articles ("voorraad_vervallen")

OUTPUT:
- The same data as the imports of OI_INPRO, WB_WEEKBEZ, AO_TIJDR,
  LM_MAT, LM_MAT_VERVALLEN, DO_ORDER, TOTINKOOP and TOTINKOOP_UB
- Optionally the assembly planning (as from Calc WerkVB)

RULES:         see Rules/import-app-export.md

TECHNICAL:
- openpyxl and pandas cannot open Bemet's xlsx (error on
  "WindowWidth"), so it is read with zipfile and ElementTree
- Rows are converted to the column names and notation of the separate
  exports and go through the same functions (*_uit_rijen in
  utils/importeren.py and utils/assemblage.py)
- In trial mode the file has its own "not changed" mark

FILES:
- utils/app_export.py       (read, check, convert, compare)
- auto_import.py            (APP_EXPORT_STAND, storing)
- utils/importeren.py, utils/assemblage.py
- tools/bemet_rapport/      (the report's queries and design)

TESTED:
- tests/test_app_export.py (made-up data, fake database)
- Read-only comparison with the real files of 30-12-2026: weekly load
  identical; 1066 active and 1032 obsolete articles
- Not tested: a real run against the database
