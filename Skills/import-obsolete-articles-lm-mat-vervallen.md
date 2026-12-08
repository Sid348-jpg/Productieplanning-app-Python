NAME:          Import obsolete articles (LM_MAT_VERVALLEN)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit
STATUS:        Built, tested with example data

GOAL:
Know the cost price of articles that are no longer active in Bemet
(obsolete), so that old scrap (for example from the old scrap lists in
Excel) can still be valued in euros.

USERS:
- Administrator: imports the file
- Colleague: sees the result in the scrap cost on the Afkeur page

HOW IT WORKS:
1. The administrator creates the LM_MAT_VERVALLEN export in Bemet as a
   txt file. It has the same columns as LM_MAT.txt.
2. On the page "Beheer (importeren)" the block "Vervallen artikelen
   importeren" states which file to load (LM_MAT_VERVALLEN.txt) and
   how many obsolete articles are in the app now.
3. The administrator selects the file; the app shows how many articles
   (and how many with a cost price) it read.
4. With "Importeren" the list is stored. The previous list of obsolete
   articles is completely replaced. The stock (LM_MAT) is not touched.
5. The automatic import (auto_import.py) also recognises the file, by
   its file name, and stores it in the same place.

INPUT:
- File LM_MAT_VERVALLEN.txt (export from Bemet, txt, UTF-16)
- Same columns as LM_MAT; only article number, description and the
  prices are used.

OUTPUT:
- List of obsolete articles with cost price
- Used by: Afkeur page (scrap cost), only when the article has no
  price in the current stock list

RULES:         see Rules/import-obsolete-articles-lm-mat-vervallen.md

TECHNICAL:
- Reading: utils/importeren.py (lees_lm_mat, is_vervallen_lijst)
- Storage: Supabase table "gegevens", row named "voorraad_vervallen"
- Price lookup: utils/afkeur_historie.py (kostprijs_per_artikel)

FILES:
- paginas/beheer.py      (import block)
- auto_import.py         (automatic import, recognised by file name)
- utils/importeren.py
- paginas/afkeur.py      (uses the prices)

TESTED:
- tests/test_vervallen_artikelen.py: recognising the file, the
  automatic import never replaces the stock, prices on the Afkeur page
  (stock price wins, obsolete price fills the gaps)
