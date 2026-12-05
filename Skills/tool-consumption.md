NAME:          Tool consumption (Gereedschapsverbruik)
CATEGORY:      Production (local program, separate from the online app)
APP VERSION:   Python / Streamlit, runs locally on one computer
STATUS:        Step 1 working: import weekly export and show consumption
               and costs per tool. Not yet: costs per article, machine or
               order (needs a link per production order, see "NEXT STEPS").

GOAL:
See how much cutting tool we use and what it costs: per week, per tool,
the most expensive tools and price changes. Later also where the tools
go (machine, operation) and which articles cost the most in tools.
The withdrawals are already registered by the Gühring TM cabinet
(tool vending cabinet); this program only reads its weekly export.

USERS:
- The user (for now only on their own laptop). Later on a computer in
  the network, reachable from other computers in the same network.
- Not part of the online app: the data (with prices) stays on the
  computer and does not go to Supabase or GitHub.

HOW IT WORKS:
1. Start: double-click start.bat (Windows) or start.sh (Mac/Linux) in
   lokaal/gereedschapsverbruik. The first time it installs itself
   (Python must be installed). The browser opens at
   http://localhost:8510.
2. Tab "Inlezen": choose the weekly export of the TM cabinet (.xlsx).
   The app proposes the week: the ISO week of the day before the date
   in the file name (export "30-11-2026.xlsx" = week 48). Year and week
   can be changed. It shows the number of lines, the total and whether
   that total matches the total in the export, and a preview.
   "Week opslaan" stores the week. A week that was already imported
   is only replaced after ticking "Ja, week vervangen".
3. Tab "Overzicht": choose the period (from week - to week). Shows:
   - net costs, average per week, pieces taken out (returns in the
     help text), number of different tools;
   - bar chart "Kosten per week" (when more than one week);
   - bar chart "Duurste gereedschappen": top 10 by cost, with share;
   - table "Alle gereedschappen" with search: cabinet number,
     description, supplier number, status, out, returned, net, last
     price, costs, share (bar) and number of weeks;
   - fold-out "Prijs veranderd": tools whose price changed in the
     period (was, now, difference in %);
   - "Excel downloaden": tabs Per gereedschap, Per week, Alle regels.
4. Tab "Per gereedschap": choose a tool (most expensive on top, type to
   search). Shows costs, net pieces, last price, supplier number, a
   bar chart of pieces per week (imported weeks without withdrawal
   count as 0; returns below the zero line) and a table per week.
5. Tab "Weken": all imported weeks (file, imported on, total of the
   export, lines, costs). "Week verwijderen" after ticking the
   confirmation.

INPUT:
- Weekly export of the Gühring TM cabinet (.xlsx), one per week.
  Columns used (exactly as in the export): Location, Artikel,
  Omschrijving, Artikel leverancier, Prijs1 [€], Artikel status,
  Total Quantity, Totale kosten [€]. One line per tool, a line without
  Artikel holds the total of the export.

OUTPUT:
- Local SQLite file with the imported weeks
- Overviews, charts and Excel (on screen / download)

TECHNICAL:
- Folder: lokaal/gereedschapsverbruik
  - app.py: the screen (Streamlit)
  - verbruik.py: reading the export, storing (SQLite) and adding up;
    no Streamlit, tested in tests/test_gereedschapsverbruik.py
  - start.bat / start.sh: create .venv, install requirements.txt the
    first time, start Streamlit on port 8510
  - .streamlit/config.toml: De Gier house style (red #D0323A)
  - .gitignore: gegevens/, *.db and .venv/ never go to GitHub
- Data file: lokaal/gereedschapsverbruik/gegevens/verbruik.db, or the
  path in environment variable GEREEDSCHAPSVERBRUIK_DB (for later, on
  a network computer).
- Tables: weken (jaar, week, bestandsnaam, ingelezen_op,
  totaal_export) and verbruik (jaar, week, locatie, artikel,
  omschrijving, artikel_leverancier, prijs, status, aantal, kosten).
- The header line is searched in the first 15 lines, so an extra line
  above it does not matter. Without "Totale kosten [€]" the costs are
  price × quantity.
- Amounts in tables use the number format of the computer (Dutch:
  1.234,56); chart axes use Dutch thousands separators.
- The speed test of the online app (tools/snelheid) does not apply:
  this is a separate program without Supabase.

NEXT STEPS (not built yet):
- Link withdrawals to production order, article, operation and
  machine. Being checked by the user: can the TM cabinet book per
  production order number? If not: build a booking in the app.
- Then: costs per article (tool costs per produced piece, with
  produced pieces from Bemet) and per machine/operation.
- Move to a computer in the network.

RULES:         see Rules/tool-consumption.md
