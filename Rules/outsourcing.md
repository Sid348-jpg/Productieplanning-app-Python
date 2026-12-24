NAME:          Rules - Outsourcing (Uitbesteding)
BELONGS TO:    Skills/outsourcing.md

RULES:
- Outsourcing files are recognised by "_UB" in the file name; they are
  never saved as material purchasing (inkoop_levertijden).
- Lines with Kostensoort 3012 (harderij) or 3070 (verzinken) are outsourcing; lees_inkoop skips them, so
  hardening/galvanizing never counts as "materiaal klaar" in the PCE.
- Prices (Prijs/Eenheid, TotaalPrijs) are not saved: they are finance data.
- One production order can have several lines (e.g. hardening and then
  galvanizing); the order tile shows all open lines.
- Lines with Besteld = N (not yet ordered, no purchase number yet) are kept
  and shown as "Daarna uitbesteden: ..." without the purchasing date (the
  verspaning status of the production order is on the tile); the key is production number +
  description, so the line stays the same when it is ordered later.
- Not yet ordered hardening (Besteld = N): the supplier comes from the article
  number of the production order: ends with IH = inductie harden at Sabo
  Boxtel, ends with CH = inzetharden at Bodycote. Otherwise the purchase line
  is used. Already ordered lines (Besteld = J) always use the purchase line.
- A line is open until Ontvangen = "J". Expected date before today = red.
- From the entry date of the purchase line (Besteld = J) until Ontvangen = J
  the order is shown on the Dashboard card "Uitbesteed (nu weg)".
- Production numbers are matched on the base number (without /001).
