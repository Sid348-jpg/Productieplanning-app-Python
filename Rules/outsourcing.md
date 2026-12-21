NAME:          Rules - Outsourcing (Uitbesteding)
BELONGS TO:    Skills/outsourcing.md

RULES:
- Outsourcing files are recognised by "_UB" in the file name; they are
  never saved as material purchasing (inkoop_levertijden).
- Lines with Kostensoort 3012 are outsourcing; lees_inkoop skips them, so
  hardening/galvanizing never counts as "materiaal klaar" in the PCE.
- Prices (Prijs/Eenheid, TotaalPrijs) are not saved: they are finance data.
- One production order can have several lines (e.g. hardening and then
  galvanizing); the order tile shows all open lines.
- A line is open until Ontvangen = "J". Expected date before today = red.
- Production numbers are matched on the base number (without /001).
