NAME:          Rules - Import obsolete articles (LM_MAT_VERVALLEN)
BELONGS TO:    Skills/import-obsolete-articles-lm-mat-vervallen.md

RULES:
- Only the administrator may import.
- The file has the same header as LM_MAT.txt; it is recognised only by
  its file name (contains "VERVALLEN"). It must never replace the
  stock: the LM_MAT block on Beheer refuses such a file, and the
  automatic import stores it separately ("voorraad_vervallen").
- A new import replaces the entire previous list of obsolete articles.
  The APP_EXPORT report only extends this list (see import-app-export).
- Obsolete articles never count as stock; they are only used for the
  cost price.
- On the Afkeur page the cost price from the current stock (LM_MAT)
  wins; the obsolete list is only used when the stock has no price.
- Article numbers are matched the same way as for the stock (upper
  case, ignoring dots, spaces and other non-letters/digits).
