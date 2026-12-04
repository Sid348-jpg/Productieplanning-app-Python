NAME:          Import stock (LM_MAT)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
Bring the current stock and prices of all articles from Bemet into the
app. The stock is used on the Stock page, the cost price for
calculating the scrap cost in euros.

USERS:
- Administrator: imports the file
- Colleague: sees the result on the Stock page and in the scrap cost

HOW IT WORKS:
1. The administrator creates the LM_MAT export in Bemet as a txt file.
2. The administrator opens the page "Gegevensbeheer" (menu heading Beheer) in the app.
3. The import for the stock states which file to load (LM_MAT.txt).
4. The administrator selects the file.
5. The app reads all lines and converts them to articles.
6. The app stores the stock in the database. The previous stock is
   completely replaced.
7. The app shows a message with the number of articles read.

INPUT:
- File LM_MAT.txt (export from Bemet, txt, not xlsx)
- Columns used: Artikel nummer, Artikel Omschrijving, Min.Voorr,
  Voorraad, Reserveringen, Kostprijs, Verkoopprijs
- The file also contains: LevTijd, Leverancier, Afvalpercentage,
  Bestel hvh, Bestelnummer, Gewijzigd door, Tekeningnummer

OUTPUT:
- List of articles (about 1100) with per article: article number,
  description, stock, reservations, minimum, cost price, sales price
- Used by: Stock page, Scrap page (cost), Dashboard

RULES:         see Rules/import-stock-lm-mat.md

TECHNICAL:
- Reading and converting: utils/importeren.py
- Storage: Supabase table "gegevens", row named "voorraad"
  (data as jsonb)
- Loading in the app: utils/opslag.py (laad_gegevens)

FILES:
- paginas/beheer.py      (import button for LM_MAT)
- utils/importeren.py    (reads and converts LM_MAT.txt)
- utils/opslag.py        (storing and loading from Supabase)
- paginas/voorraad.py    (shows the stock)

TESTED:
- Import of LM_MAT.txt: over 1100 articles read
- Cost price and sales price are in Supabase
- Stock page shows the new data, also online and on phone
