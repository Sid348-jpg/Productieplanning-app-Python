NAME:          Rules - Import purchase data and automatic import
BELONGS TO:    Skills/import-purchase-and-automatic-import.md

RULES (automatic import):
- The script stores every file exactly as the Beheer page does; the
  same rules as the separate import skills apply.
- The file type is recognized by the header line, not by the file name.
- Never store an empty list: then the file is wrong and nothing is
  stored.
- Unchanged files are skipped, unless --alles is given.
- Large lists are sent to Supabase in pieces of 500 rows.

RULES (purchase data):
- Only purchase lines with a production number are used; lines without
  one (material for stock) are skipped.
- The production number is stored as the base number (without /001).
- Per production order one row:
  - inkoop_besteld  = earliest Datum ingevoerd
  - verwacht        = latest Datum verwacht
  - ontvangen       = latest Datum ontvangen, only if all lines are
                      received (otherwise empty)
  - materiaal_klaar = per line the later of Datum verwacht and Datum
                      ontvangen; of those the latest
- Re-importing updates known production orders; old ones are kept.
- How the PCE uses these dates: see Rules/pce-calculation.md.
