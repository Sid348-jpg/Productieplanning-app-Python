NAME:          Rules - Import weekly load (WB_WEEKBEZ)
BELONGS TO:    Skills/import-weekly-load-wb-weekbez.md

RULES:
- Only the administrator may import.
- A new import replaces the entire previous weekly load.
- The file is UTF-16 with fixed column widths (no separator).
- Customer name is not shown (always De Gier).
- Merged/discontinued work centers:
  - DR0041 (Sprint 65-3) no longer exists → everything counts toward
    DR0042
  - FR001 (old code of H50-1) no longer exists → everything counts toward FR006 (H50-1)
  - VT001 (Habrama) no longer exists → everything counts toward VT005
  - VS001 (Velzen) → everything counts toward VS002
- Every work center belongs to a machine group from the fixed list of
  work centers (A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden - Kasto - Boren, E Overige; DR006 without a group).
- Setup time, cycle time and batch size from this file are the planned
  values; for the PCE the actual values from the scrap window are used.
