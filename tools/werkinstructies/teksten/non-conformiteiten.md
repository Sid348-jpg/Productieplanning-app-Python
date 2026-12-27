titel: Werkinstructie Non-conformiteiten
pad: Kwaliteit › Non-conformiteiten
lead: Hier zie je hoeveel onderdelen zijn afgekeurd, waardoor dat komt en wat het kost.

## Waarvoor gebruik je deze pagina

Een non-conformiteit is hier een afgekeurd onderdeel. Je ziet de afkeur per artikel en per productieorder. Zo zie je welke artikelen, machines of oorzaken aandacht nodig hebben.

Je ziet de pagina als de beheerder hem aan je account heeft gegeven. Je kijkt er alleen: op deze pagina kun je niets invoeren, wijzigen of verwijderen.

## De pagina in één oogopslag

![De pagina Non-conformiteiten met de keuzes, de tellers en de lijst met artikelen](non-conformiteiten-1.jpg)

1. **Gegevens**: uit welke bron je kijkt. Deze keuze zie je alleen als je de oude Excel-lijsten mag inzien.
2. **Machinegroep**: kies een groep, of **Alle groepen**.
3. **Bewerkingsplaats**: kies één machine, of **Alle machines**.
4. **Tellers** voor je keuze: geproduceerd, goed, afkeur in procenten en de afkeurkosten.
5. **Artikelen**: één balk per artikel. De hoogste afkeurkosten staan bovenaan.

## Een artikel en zijn orders bekijken

1. Kies eventueel een **Machinegroep** en een **Bewerkingsplaats**.
2. Klik op de balk van een artikel.
3. Je ziet per productieorder een vak, de nieuwste bovenaan. Daarin staan de machines, goed, afkeur, kosten, de oorzaken (als die zijn ingevuld) en de operator.
4. Er staan 30 artikelen tegelijk. Met **Toon meer** zie je de rest.

![Het artikel F.1004.10 opengeklapt met drie productieorders](non-conformiteiten-2.jpg)

### Voorbeeld

Artikel F.1004.10 heeft 3 orders, 12 stuks afkeur en € 504,00 kosten. De kostprijs is € 42,00 per stuk.

- Order 80028/001: 391 goed en 9 afkeur. Afkeur: 9 ÷ (391 + 9) = 2,25%, op het scherm 2,2%. Kosten: 9 × € 42,00 = € 378,00.
- De drie orders samen: 9 + 1 + 2 = 12 stuks. 12 × € 42,00 = € 504,00.

## Een meetrapport openen

1. Zoek een order met het gele vakje **meetrapport(en) · tik om te openen**.
2. Tik op het vak van die order.
3. Klik in het venster **Meetrapporten** bij het bestand op **Openen** (de knop kan afgekort zijn tot "Op...").
4. Sluit het venster met het kruisje.

![Het venster Meetrapporten van order 80028/001](non-conformiteiten-3.jpg)

## Oude Excel-lijsten meenemen

1. Kies bij **Gegevens** een van deze drie:
   - **Gereedmeldingen (app)**: alleen wat in de app is gemeld. Dit staat standaard aan.
   - **Oude afkeurlijsten (Excel)**: alleen de oude lijsten.
   - **App en Excel samen**: beide, zonder dubbeltelling.
2. Lees bij **App en Excel samen** de regel onder de keuze: daar staat vanaf welke dag alleen de app telt.

![De keuze App en Excel samen met de uitleg over de begindatum](non-conformiteiten-4.jpg)

### Voorbeeld

Met alleen de app: 10.240 geproduceerd en 37 orders. Met app en Excel samen: 10.725 geproduceerd en 42 orders/regels. In de demo tellen de Excel-regels van vóór 14-09-2026 mee.

De oude lijsten worden ingelezen door de beheerder, op de pagina Gegevensbeheer, tabblad **Importeren**, blok **Afkeurlijsten importeren**.

## Kleuren en betekenis

| Kleur van de streep en het label | Afkeur |
|---|---|
| Groen | minder dan 5% |
| Oranje | van 5% tot 10% |
| Rood | 10% of meer |

De teller **Afkeur** bovenaan heeft dezelfde kleuren.

## Goed om te weten

- Afkeur in procenten = afkeur ÷ (goed + afkeur) × 100.
- Afkeurkosten = aantal afkeur × kostprijs. Dus niet de verkoopprijs.
- De kostprijs komt uit de geïmporteerde voorraadlijst. Staat hij daar niet, dan uit de lijst met vervallen artikelen.
- De tellers tellen alle gereedmeldingen op. Is een order op meer bewerkingen gereed gemeld, dan telt **Geproduceerd** de stuks per bewerking. In het voorbeeld zijn dat 391 goed voor FR003 en wassen samen.
- De gereedmeldingen komen uit het venster dat je invult bij het stoppen en gereedmelden van een order. De voorraadprijzen worden tot 15 minuten onthouden. Met **Gegevens verversen** in het menu haal je ze opnieuw op.
- Een Excel-regel heeft geen ordernummer. Je ziet dan "Excel" met een datum, en de teller spreekt van regels.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Nog geen afkeurregistraties voor deze keuze." | Voor deze groep of machine is niets gemeld. | Kies **Alle groepen** of **Alle machines**. |
| "Geen kostprijs gevonden voor: ..." | Het artikel heeft geen prijs in de voorraadlijst. Het telt als € 0,00. | Geef het door aan de beheerder. |
| Geen keuze **Gegevens** | Je mag de oude lijsten niet inzien, of ze zijn nog niet ingelezen. | Vraag de beheerder. |
| "Laden mislukt" | De gegevens konden niet worden opgehaald. | Laad de pagina opnieuw. Blijft het, meld het bij de beheerder. |
