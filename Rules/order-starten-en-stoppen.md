NAAM:          Regels - Order starten en stoppen
HOORT BIJ:     Skills/order-starten-en-stoppen.md

REGELS:
- Status en gereedmelding gelden per bewerking
  (productieordernummer + bewerkingsplaats), niet per hele order.
- Onderscheid:
  - bewerkingsplaats = de regel in de planning (voor status en
    doorstrepen)
  - machine = waarop echt gedraaid is
- Frezen (groep C): meerdere orders tegelijk op één machine mogelijk
  (huis en deksel door elkaar), elk apart starten/stoppen via de eigen
  regel.
- Andere groepen: één order tegelijk per machine.
- Groep E (Overige): nog geen starten/afkeur tot de afkeuroorzaken
  voor die groep bepaald zijn.
- De tijd op de machine telt in de PCE alleen binnen het werkrooster
  (nacht, weekend en vrije dagen tellen als nul), behalve de ingevulde
  onbemande uren: die tellen erbij.
