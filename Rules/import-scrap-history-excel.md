NAME:          Rules - Import scrap history (Excel scrap lists)
BELONGS TO:    Skills/import-scrap-history-excel.md

RULES:
- Only the administrator may import.
- Only siddiq.klein@degierdrivesystems.com may read and write the table
  afkeur_historie (Row Level Security); the same address must be
  BEHEERDER_EMAIL in the app.
- The lists go into their own table (afkeur_historie), not into
  afkeur_registraties. What happens with them later is decided
  separately.
- A new import of a list replaces only the rows of that list.
- Only rows with an article number count; empty formula rows are
  skipped.
- "aantal geproduceerd" includes scrap: good = produced - scrap.
- Lists and machine groups: Sprints/CTX = A Draaien, EMAG = B Eisele -
  Emag, Hecs = C Frezen, Vertanding = D Vertanden.
- Machine names:
  - EMAG = DR001
  - HEC1, HEC3 (and HEC-01, HEC-03, HEC-1(HEC3)) = FR005 HEC500D 1
  - HEC2, HEC4 (and HEC-04) = FR004 HEC500D 2
  - H50-1 = FR001, H50-2 = FR002, H50-3 = FR003
  - H50 without number: articles starting with F.HS.KL, F.DL.KL,
    F.HS.GWM or F.DL.GWM = H50-1, all others = H50-2
  - P60 = VT003, P90 = VT004, P200 = VT002
  - 50 (also 50-1 and 50/65-1) = DR003 Sprint 50
  - 65-1 (also 6--1) = DR004
  - 65-2 / 65-3 = DR0042 machine Sprint 65-2 / 65-3;
    65-2/65-3 = DR0042 without machine
  - Star-1 / Star-2 = DR0043 machine Star SR38-1 / SR38-2;
    Star without number = DR0043 without machine
  - CTX = DR005
  - The machine group follows the machine: turning machines in the
    Vertanding list count under Draaien.
  - Hecs list without machine: the same rule as H50 without number
    (KL/GWM articles = H50-1, others = H50-2).
  - Other lists without machine (or unknown machine): only the machine
    group of the list.
- Causes:
  - "Makering" = Markering.
  - "Persoonlijk fout" = Operator fout for A, B and D; for C (Frezen)
    it stays Persoonlijk fout, as in the app.
  - "Trilling pakkingsvlak" is a cause of C (Frezen), also in the app.
  - Scrap without a cause: the difference goes to "Onbekend"; if a
    cause cell contains text such as "NIET GEMETEN", that becomes the
    cause.
  - More scrap in the causes than in "afkeur totaal": the sum of the
    causes counts.
  - An unknown cause column stops the import with a message.
- Dates: all dates are put in the year of the list (the most common
  year); typing errors such as 24=4-2026 are corrected; rows without
  a usable date are kept without a date.
- Article numbers: spaces, comma instead of dot, lowercase first
  letter and a missing dot after F/P/E are corrected.
- Article numbers checked by the planner (Dec 2026) are replaced by
  the correct number from LM_MAT (list ARTIKEL_CORRECTIES in
  utils/afkeur_historie.py), so a new import keeps them correct.
  Only exact matches are replaced. F.WW76.01.NF03_GWK_VDL_Tes stays as
  it is, without a cost price (decision of the planner).
- Everything corrected is stored per row (column correcties) and
  shown before importing.
