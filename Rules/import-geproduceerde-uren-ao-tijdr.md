NAAM:          Regels - Import geproduceerde uren (AO_TIJDR)
HOORT BIJ:     Skills/import-geproduceerde-uren-ao-tijdr.md

REGELS:
- Alleen de beheerder mag importeren.
- Per week een nieuw bestand importeren.
- Oude weken blijven altijd bewaard; een opnieuw geïmporteerde week
  vervangt alleen die week.
- Het bestand is UTF-16 met vaste kolombreedtes (geen scheidingsteken).
- Samengevoegde/vervallen bewerkingsplaatsen worden net als bij de
  weekbezetting omgezet: DR0041 → DR0042, FR001 → FR003,
  VT001 → VT005, VS001 → VS002.
- Benutting % = geproduceerde uren / WeekCapa x 100%
  (WeekCapa = capaciteit in uren per week uit de vaste lijst
  bewerkingsplaatsen).
- De geproduceerde uren staan alleen op de Benutting-pagina, niet in
  de Productieplanning.
