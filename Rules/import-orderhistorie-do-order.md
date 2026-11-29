NAAM:          Regels - Import orderhistorie (DO_ORDER)
HOORT BIJ:     Skills/import-orderhistorie-do-order.md

REGELS:
- Alleen de beheerder mag importeren.
- Zo vaak importeren als gewenst; nooit oude orders weggooien.
- Alleen artikelen die beginnen met F. of P. worden meegenomen
  (filter zowel in de Bemet-export als in de app).
- Een order telt als geproduceerd als:
  status is 9 t/m X  ÉN  Geproduceerd > 0
  (status 9 = order gereed in de productie)
- Het jaar van de order volgt uit de datum "Productie gereed".
- Let op: "Productie gereed" is de geplande datum waarop de order
  ingepakt op de pallet klaar moet zijn, niet de echte gereeddatum.
  Orders kunnen daardoor een datum in 2027 hebben; soms is
  Productie gereed gelijk aan de levertijd.
- De orderhistorie staat in een eigen tabel, niet in de tabel
  "gegevens" (de lijst is te groot).
