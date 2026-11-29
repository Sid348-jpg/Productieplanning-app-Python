NAAM:          Regels - Voorraad-pagina met artikelvenster
HOORT BIJ:     Skills/voorraad-pagina-met-artikelvenster.md

REGELS:
- Kolom verkoopprijs wordt niet getoond (wel ingelezen).
- Status per artikel:
  - Gepland (paars): het artikel staat in de productieplanning maar
    is nog niet gestart
  - In productie (groen), Gestopt (oranje), Storing (rood),
    Onderhoud (🔧), Order Gereed (blauw): de status uit de planning
    (regels: zie Rules/productieplanning-met-capaciteit.md)
  - Meerdere orders: de belangrijkste status telt (In productie,
    Gestopt, Storing, Onderhoud, Gepland, Order Gereed)
  - Geen status: het artikel staat niet in de planning
  - Verdwijnt de order uit de planning, dan vervalt de status.
- "Hoe vaak geproduceerd" telt orders uit de orderhistorie met
  status 9 t/m X én Geproduceerd > 0, in het jaar van Productie gereed.
- Artikelnummer blauw onderstreept (klikbaar) en vast links bij
  horizontaal scrollen; kolomkoppen blijven staan bij verticaal scrollen.
