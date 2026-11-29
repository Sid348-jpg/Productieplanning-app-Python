NAAM:          Regels - Orders-pagina
HOORT BIJ:     Skills/orders-pagina.md

REGELS:
- Alleen openstaande orders (afgesloten statussen worden bij de
  import al weggelaten).
- Klantnaam wordt niet getoond.
- Te produceren = Totaal - Gereed.
- Voortgang = Gereed / Totaal (als balk).
- De Bemet-status wordt niet getoond; in plaats daarvan de status uit
  de planning: Gepland (paars), In productie (groen), Gestopt (oranje),
  Storing (rood), Onderhoud (🔧), Order Gereed (blauw). Regels voor
  storing/onderhoud: zie Rules/productieplanning-met-capaciteit.md.
- Artikelnummer vast links bij horizontaal scrollen; kolomkoppen
  blijven staan bij verticaal scrollen.
