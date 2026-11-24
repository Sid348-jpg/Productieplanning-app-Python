NAAM:          Import orderhistorie (DO_ORDER)
CATEGORIE:     Imports
APP-VERSIE:    Python / Streamlit (alleen in de Python-versie)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Ook de oude en afgesloten productieorders in de app zetten. Daarmee kan
de app laten zien hoe vaak een artikel dit jaar is geproduceerd. Dat is
nodig om te zien welke producten vaak gemaakt worden, zodat de
minimumvoorraad herzien kan worden.

GEBRUIKERS:
- Beheerder: importeert het bestand (zo vaak als hij wil)
- Collega: ziet het resultaat in het artikelvenster op de
  Voorraad-pagina

WERKING:
1. De beheerder maakt in Bemet de export DO_ORDER als txt-bestand
   (orders van dit jaar), met het exportfilter op artikelnummer
   (do_matnr) en productiedatum (do_prdate).
2. De beheerder opent in de app de pagina "Beheer (importeren)".
3. Bij de import voor de orderhistorie staat welk bestand geladen moet
   worden (DO_ORDER.txt).
4. De beheerder kiest het bestand.
5. De app leest alle regels en houdt alleen artikelen over die beginnen
   met F. of P.
6. De app voegt de orders samen met de al bewaarde orderhistorie:
   - Een order die al bekend is wordt bijgewerkt.
   - Een nieuwe order wordt toegevoegd.
   - Oude orders die niet in het bestand staan blijven bewaard.
7. De app toont een melding met het aantal orders en hoeveel daarvan
   als geproduceerd tellen.

INVOER:
- Bestand DO_ORDER.txt (export uit Bemet, txt)
- Gebruikte gegevens: productienummer, artikelnummer, status,
  geproduceerd (aantal), productie gereed (datum)

UITVOER:
- Orderhistorie met één regel per productienummer
  (na opschonen ongeveer 8400 orders)
- Gebruikt door: artikelvenster op de Voorraad-pagina
  ("hoe vaak dit jaar geproduceerd")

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

TECHNIEK:
- Inlezen, filteren en samenvoegen: utils/importeren.py
- Opslag: eigen Supabase-tabel "orderhistorie"
  (één regel per productienummer; ingelogden lezen,
  alleen beheerder schrijft)

BESTANDEN:
- paginas/beheer.py              (importknop voor DO_ORDER)
- utils/importeren.py            (leest, filtert F./P. en voegt samen)
- components/artikel_details.py  (artikelvenster op Voorraad,
                                  "hoe vaak geproduceerd")

GETEST:
- Eerste import: 20702 orders, 8645 geproduceerd
- Na filter op F. en P. en opschonen: 8375 orders over
- Opnieuw importeren werkt bekende orders bij zonder oude te verliezen

NOG TE BOUWEN:
- Overzicht van producten die meer dan 8 keer per jaar worden gemaakt
  (om de minimumvoorraad te herzien).