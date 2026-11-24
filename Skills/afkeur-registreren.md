NAAM:          Afkeur registreren
CATEGORIE:     Productie
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Bij het gereedmelden van een bewerking vastleggen hoeveel goede en
afgekeurde onderdelen er zijn gemaakt, waarom er afkeur was, wie de
1e productcontrole deed, en de meetrapporten bewaren. Ook de werkelijke
insteltijd en cyclustijd worden hier ingevuld voor de PCE.

GEBRUIKERS:
- Collega/operator: vult het afkeurscherm in bij gereedmelden
- Beheerder: kan registraties wijzigen of verwijderen

WERKING:
1. De operator stopt een order en antwoordt "Ja" op
   "Is de order gereed?" (zie skill Order starten en stoppen).
2. Het afkeurscherm gaat open (in het midden van het scherm), met
   productieordernummer, artikelnummer en bewerkingsplaats al ingevuld.
3. De operator vult in:
   - operatornaam (keuzelijst)
   - machine waarop gemaakt
   - wie de 1e productcontrole deed
   - aantal goed
   - afkeur: aantal per oorzaak (de oorzaken horen bij de machinegroep)
   - werkelijke insteltijd in minuten
   - werkelijke cyclustijd in seconden per stuk
   - meetrapporten: één of meerdere bestanden kiezen vanaf het eigen
     apparaat
4. De operator klikt op Opslaan.
5. De app bewaart de registratie en uploadt de meetrapporten.
6. De bewerking krijgt de status "Order Gereed" en wordt in de planning
   doorgestreept.

INVOER:
- Operatornaam, machine, 1e productcontrole
- Aantal goed
- Aantal afkeur per oorzaak
- Insteltijd (minuten) en cyclustijd (seconden per stuk)
- Meetrapporten (één of meer bestanden)

UITVOER:
- Afkeurregistratie in de database
- Meetrapporten in de online opslag
- Status "Order Gereed" voor de bewerking
- Gegevens voor de Afkeur-pagina, PCE en Controle

REGELS:
- Afkeuroorzaken per machinegroep:
  A Draaien, B Eisele - Emag, C Frezen, D Vertanden - Kasto - Boren
  (elk een eigen lijst). Voor groep E (Overige) en machines zonder
  groep worden de oorzaken nog aangeleverd.
- Oorzaak "Instellen machine" (machine setup): maximaal 3 afkeurdelen.
- Operatornamen en machinenummers worden na de eerste invoer onthouden
  in de keuzelijst.
- Insteltijd altijd in minuten, cyclustijd altijd in seconden per stuk
  (zodat het nooit door elkaar loopt).
- Geen tekst "voorlopige PCE" in het scherm (was verwarrend).
- Meerdere meetrapporten tegelijk mogelijk (bij Frezen soms wel
  10 per order).
- Bij gereedmelding zonder meetrapport (groep A t/m D) verschijnt een
  melding in de Controle-tab.
- Ingelogden mogen registraties lezen en toevoegen; alleen de beheerder
  mag wijzigen of verwijderen.
- Afkeur % = afkeur / (goed + afkeur) x 100%.
- Afkeurkosten = aantal afkeur x kostprijs (uit LM_MAT).

TECHNIEK:
- Opslag registraties: Supabase-tabel "afkeur_registraties"
  (o.a. kolommen bewerkingsplaats en meetrapporten)
- Opslag meetrapporten: Supabase-bucket "meetrapporten"
- Afkeuroorzaken per groep: data/afkeur_oorzaken.py

BESTANDEN:
- components/afkeur_popup.py   (het afkeurscherm)
- data/afkeur_oorzaken.py      (oorzaken per machinegroep A-D)
- components/order_actie.py    (opent het afkeurscherm na "gereed? Ja")

GETEST:
- Registratie komt in Supabase
- Meerdere meetrapporten uploaden werkt
- Bewerking wordt doorgestreept in de planning