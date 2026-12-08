NAME:          Rules - Import stock (LM_MAT)
BELONGS TO:    Skills/import-stock-lm-mat.md

RULES:
- Only the administrator may import.
- A new import replaces the entire previous stock (no merging).
- Amounts are in the file as "€ 3,4798" (euro sign, comma, 4 decimals);
  the app converts them to numbers.
- Scrap cost is calculated with the cost price, not the sales price.
- The sales price is read in, but not shown on the Stock page.
- A file whose name contains "VERVALLEN" (LM_MAT_VERVALLEN.txt) is
  refused here: it has the same columns but holds obsolete articles.
  It has its own import (see import-obsolete-articles-lm-mat-vervallen).
