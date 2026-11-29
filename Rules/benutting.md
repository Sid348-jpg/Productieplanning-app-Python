NAAM:          Regels - Benutting
HOORT BIJ:     Skills/benutting.md

REGELS:
- Benutting % = geproduceerde uren / WeekCapa x 100%.
- Getoond per bewerkingsplaats (machine), niet opgeteld per
  machinegroep; met het filter zijn de machines per groep te bekijken.
- Samengevoegde/vervallen bewerkingsplaatsen: DR0041 telt bij DR0042,
  VT001 bij VT005, VS001 bij VS002
  (WeekCapa 120), FR001 telt bij FR003.
- AFPERS hoort bij groep E (Overige).
- Reservemachines (nu DR003 Sprint 50, "reserve": True in
  data/bewerkingsplaatsen.py): per machine gewoon zichtbaar met %, maar
  in de totalen (Totaal selectie en dashboardtegel) tellen alleen de
  geproduceerde uren mee, niet de capaciteit. Totaal kan dan boven 100%
  komen: dan was de reserve echt nodig.
- In de Productieplanning (capaciteitstabel) telt een reservemachine
  met 0 uur capaciteit: alles wat erop gepland staat is extra en drukt
  op de groep. Per machine staat hij als "reserve" in de tabel.
- De benutting staat alleen op deze pagina, niet in de
  Productieplanning.
