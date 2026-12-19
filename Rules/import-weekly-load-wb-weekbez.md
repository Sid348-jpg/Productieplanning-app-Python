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
  - Milling (group C): FR001 H50-1, FR002 H50-2, FR003 H50-3, FR004
    HEC500D 2, FR005 HEC500D 1. Old app codes FR006/FR007/FR008 count
    toward FR001/FR002/FR003
  - VT001 (Habrama) no longer exists → everything counts toward VT005
  - VS001 (Velzen) → everything counts toward VS002
- Every work center belongs to a machine group from the fixed list of
  work centers (A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden, E Heugel productie, F Overige (now empty), G Wassen, H Afpersen, I Brootsen; DR006 without a group).
- Setup time, cycle time and batch size from this file are the planned
  values; for the PCE the actual values from the scrap window are used.
- At every import (Beheer and auto_import.py) the planned hours per week
  and machine are also kept (row "planning_historie", for Machinebenutting):
  future weeks are replaced by the newest planning, the current week is
  fixed at the first import in that week, past weeks stay as they were.
