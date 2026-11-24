NAAM:          Import productieorders (OI_INPRO)
CATEGORIE:     Imports
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
De openstaande productieorders uit Bemet in de app zetten. De orders
worden gebruikt op de Orders-pagina, voor de status per artikel en voor
de startdatum (datum invoer) in de PCE-berekening.

GEBRUIKERS:
- Beheerder: importeert het bestand
- Collega: ziet het resultaat op de Orders-pagina, Voorraad-pagina
  en in de PCE

WERKING:
1. De beheerder maakt in Bemet de export OI_INPRO als txt-bestand.
2. De beheerder opent in de app de pagina "Beheer (importeren)".
3. Bij de import voor de orders staat welk bestand geladen moet worden
   (OI_INPRO.txt).
4. De beheerder kiest het bestand.
5. De app leest alle regels en laat orders met een afgesloten status weg.
6. De app bewaart de orders in de database. De vorige orderlijst wordt
   helemaal vervangen.
7. De app toont een melding met het aantal ingelezen orders.

INVOER:
- Bestand OI_INPRO.txt (export uit Bemet, txt)
- Gebruikte kolommen: ProductieNummer, Artikelnummer, Bestelhoeveelheid,
  Gereed, Status, Leverdatum, Datum invoer

UITVOER:
- Lijst met openstaande productieorders (ongeveer 160 stuks) met per
  order: productienummer, artikelnummer, totaal, gereed, te produceren,
  leverdatum, datum invoer
- Gebruikt door: Orders-pagina, Voorraad-pagina (status), PCE-pagina
  (datum invoer), Dashboard

REGELS:
- Alleen de beheerder mag importeren.
- Een nieuwe import vervangt de hele vorige orderlijst.
- Status in OI_INPRO = voortgang van de order in Bemet:
  1 bezig met invoer, 2 calculatie wacht op afronding, 3 offertebrief,
  4 offerte meenemen, 5 orderbevestiging, 6 vrijgegeven voor productie,
  7 in productie gegeven, 8 productiepapieren geprint,
  9 product intern gereed/Exped., A nalevering verzorgen,
  B deelfactuur/nalevering, C afgesproken deellevering,
  D verzending compleet, E compleet gefactureerd, F beveiligd,
  H klaarzetten voor historie, I indirect, X productie afgesloten
- Orders met status 9, A, B, C, D, E, F, H, I en X worden bij de import
  weggelaten (die zijn gereed of afgesloten).
- Op de Orders-pagina wordt de Bemet-status niet getoond; in plaats
  daarvan staat de status uit de planning (Gepland, In productie,
  Gestopt, Order Gereed).
- Datum invoer is bij alle orders gevuld en is de start van de
  doorlooptijd in de PCE (start kan nooit vóór de datum invoer liggen).
- OI_INPRO bevat geen oude/afgesloten orders; daarvoor is er de
  aparte import Orderhistorie (DO_ORDER).

TECHNIEK:
- Inlezen en omzetten: utils/importeren.py
- Opslag: Supabase-tabel "gegevens", regel met naam "orders"
  (data als jsonb)
- Laden in de app: utils/opslag.py (laad_gegevens)
- Status per order: utils/status.py (status_per_order)

BESTANDEN:
- paginas/beheer.py      (importknop voor OI_INPRO)
- utils/importeren.py    (leest en zet OI_INPRO.txt om)
- utils/opslag.py        (bewaren en laden uit Supabase)
- utils/status.py        (status uit de planning per order)
- paginas/orders.py      (toont de orders)

GETEST:
- Import van OI_INPRO.txt: ongeveer 160 openstaande orders ingelezen
- Afgesloten statussen worden weggelaten
- Orders-pagina toont de nieuwe gegevens, ook online en op telefoon