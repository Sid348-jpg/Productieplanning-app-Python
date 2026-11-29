NAAM:          Regels - Import weekbezetting (WB_WEEKBEZ)
HOORT BIJ:     Skills/import-weekbezetting-wb-weekbez.md

REGELS:
- Alleen de beheerder mag importeren.
- Een nieuwe import vervangt de hele vorige weekbezetting.
- Het bestand is UTF-16 met vaste kolombreedtes (geen scheidingsteken).
- Klantnaam wordt niet getoond (altijd De Gier).
- Samengevoegde/vervallen bewerkingsplaatsen:
  - DR0041 (Sprint 65-3) bestaat niet meer → alles telt bij DR0042
  - FR001 bestaat niet meer → alles telt bij FR003
  - VT001 (Habrama) bestaat niet meer → alles telt bij VT005
  - VS001 (Velzen) → alles telt bij VS002
- Elke bewerkingsplaats hoort bij een machinegroep uit de vaste lijst
  bewerkingsplaatsen (A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden - Kasto - Boren, E Overige; DR006 zonder groep).
- Insteltijd, cyclustijd en seriegrootte uit dit bestand zijn de
  geplande waarden; voor de PCE worden de werkelijke waarden uit het
  afkeurscherm gebruikt.
