NAAM:          Boekingen wijzigen en verwijderen
CATEGORIE:     Beheer
APP-VERSIE:    Python / Streamlit
STATUS:        Gebouwd en getest met testgegevens; nog testen met Supabase

DOEL:
Foute boekingen herstellen zonder in Supabase te hoeven werken:
een verkeerde start- of stoptijd, een per ongeluk gestarte order,
een verkeerd ingevulde insteltijd of cyclustijd, of een onterechte
gereedmelding.

GEBRUIKERS:
- Beheerder: kan alle boekingen van een bewerking wijzigen en verwijderen
- Collega/operator: ziet dit blok niet

WERKING:
1. De beheerder klikt in de Productieplanning op een regel; het venster
   "Order starten / stoppen" gaat open.
2. Onderaan staat de schakelaar
   "Boekingen wijzigen of verwijderen (beheerder)". Zet die aan.
3. De app toont alle boekingen van deze bewerking
   (productieorder + bewerkingsplaats), vers uit de database:
   - Start/stop-boekingen: machine, operator, start, stop, onbemand
   - Gereedmeldingen en afkeur: goed, afkeur, insteltijd, cyclustijd,
     meetrapporten
4. Bij elke boeking staan twee knoppen:
   - Wijzigen: de velden verschijnen, aanpassen en Opslaan
   - Verwijderen: eerst bevestigen met "Ja, verwijderen"
5. Na opslaan of verwijderen ziet iedereen de nieuwe stand meteen
   (status in planning, PCE, Afkeur, Controle).

INVOER:
- Start/stop: machine, operator, startdatum en -tijd, gestopt ja/nee,
  stopdatum en -tijd, onbemand ja/nee, uren onbemand
- Gereedmelding: machine, operator, 1e productcontrole, aantal goed,
  afkeurregels (oorzaak + aantal), insteltijd (min), cyclustijd (sec),
  meetrapporten behouden of weghalen, gereedgemeld ja/nee

UITVOER:
- Gewijzigde of verwijderde regel in order_starts of afkeur_registraties
- Weggehaalde meetrapporten worden ook uit de opslag verwijderd

REGELS:
- Alleen de beheerder (BEHEERDER_EMAIL) ziet het blok.
- Stoptijd moet na de starttijd liggen.
- Dezelfde controles als bij het afkeurscherm: oorzaak en aantal per
  afkeurregel, maximum aantal delen per oorzaak, bij gereedmelding
  insteltijd en cyclustijd verplicht.
- Gereedmelding verwijderen of "gereedgemeld" uitzetten: de bewerking
  staat daarna weer op Gestopt of In productie.
- Wordt er niets gewijzigd (Supabase geeft geen regel terug), dan toont
  de app een melding: dan staat Row Level Security het niet toe.

TECHNIEK:
- Tabellen: order_starts en afkeur_registraties (wijzigen = update,
  verwijderen = delete, op id)
- Meetrapporten: bucket "meetrapporten" (remove)
- Supabase moet de beheerder UPDATE en DELETE toestaan op beide tabellen
  en DELETE op de bucket (Row Level Security / storage policies)

BESTANDEN:
- components/boekingen_beheer.py  (het blok met Wijzigen/Verwijderen)
- components/order_actie.py       (toont het blok voor de beheerder)

GETEST:
- Insteltijd wijzigen (900 -> 90 min) werkt
- Lopende order een stoptijd geven werkt
- Start/stop-boeking verwijderen werkt
- Gereedmelding verwijderen werkt, meetrapport wordt mee verwijderd
- (getest met nep-database; nog testen met de echte Supabase)
