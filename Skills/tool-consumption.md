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
- The user, on their own laptop (the laptop runs the program) and on
  their phone (or another computer) through the same (wi-fi) network
  or, from outside the company, through Tailscale, with a password. Later the program can move to a computer in the
  network.
- Not part of the online app: the data (with prices) stays on the
  computer and does not go to Supabase or GitHub.

HOW IT WORKS:
1. Start: double-click start.bat (Windows) or start.sh (Mac/Linux) in
   lokaal/gereedschapsverbruik. The first time it installs itself
   (Python must be installed). The browser opens at
   http://localhost:8510.
2. Tab "Inlezen": choose one or more weekly exports of the TM cabinet
   (.xlsx) at once (e.g. all old exports in one go). A table shows per
   file: file name, year and week (proposed: the ISO week of the day
   before the date in the file name, export "30-11-2026.xlsx" = week
   48; year and week can be changed in the table), lines, costs and
   whether the total matches the total in the export ("klopt", "wijkt
   af", "geen totaal"). "Regels per bestand bekijken" shows the lines of
   one file. "Opslaan (n weken)" stores the new weeks; weeks already
   imported are skipped unless "Ja, bestaande weken vervangen" is
   ticked. Two files for the same week cannot be saved. A message
   says which weeks were new, replaced or skipped; the file list is
   then emptied. All stored weeks stay in the data file on the laptop;
   new weeks are added to them.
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
6. Tab "Telefoon" (only on the laptop itself):
   - "1. Wachtwoord": set the password for phone access (twice, at
     least 6 characters). The line below says whether one is set.
     "Toegang via netwerk dichtzetten" removes the password.
   - "2. Openen op de telefoon": the link (http://<laptop IP>:8510)
     and a QR code to scan with the phone camera, with tips (Windows
     firewall, guest networks, add to home screen).
   - "3. Van buiten het bedrijf (Tailscale)": when Tailscale runs on
     the laptop, the Tailscale link (http://<MagicDNS name>:8510, with
     the Tailscale IP as fall-back) and a QR code; otherwise a short
     instruction to install Tailscale (see README).
7. On the phone: open the link; without a password set a message says
   to set one on the laptop; otherwise log in with the password. Then
   all tabs except "Telefoon" work as on the laptop (also importing an
   export from the phone). The login lasts as long as the browser tab
   stays connected; after the phone was locked for a while, log in
   again.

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
  - verbruik.py: reading the export, storing (SQLite, also several
    exports at once: sla_exports_op) and adding up;
    no Streamlit, tested in tests/test_gereedschapsverbruik.py
  - toegang.py: phone access: local or network visitor
    (st.context.ip_address; None or loopback = the laptop itself),
    password hash (PBKDF2-SHA256 with salt) in gegevens/instellingen.json,
    the laptop's network address, the Tailscale address (output of
    `tailscale status --json`, remembered 60 seconds) and the QR code
    (segno)
  - start.bat / start.sh: create .venv the first time, install missing
    packages from requirements.txt on every start, start Streamlit on
    port 8510 (listens on the network too)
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
- Phone access from outside the company: via Tailscale (private,
  encrypted network between the user's own devices). Nothing is put
  online and no port is opened in the company network. Needs
  permission of IT to install Tailscale on the work laptop.

RULES:         see Rules/tool-consumption.md
