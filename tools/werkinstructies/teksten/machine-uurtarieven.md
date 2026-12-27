titel: Werkinstructie Machine-uurtarieven
pad: Finance › Machine-uurtarieven
lead: Hier reken je uit wat een uur op een machine kost: de machine zelf, de operator en de overhead samen.

## Waarvoor gebruik je deze pagina

Je berekent per bewerkingsplaats (een machine of machineplek, bijvoorbeeld DR004) het machine-uurtarief. Dat zijn alle kosten van de machine per jaar, gedeeld door de productieve uren per jaar. Tel je de operator en de overhead erbij, dan heb je de **integrale kostprijs per uur**. Overhead zijn de kosten die niet bij één machine horen, zoals kantoor en software.

Alleen de beheerder en de collega's met Finance-toegang zien deze pagina.

## De pagina in één oogopslag

![De pagina met de knoppen bovenaan en het eerste tabblad](machine-uurtarieven-1.jpg)

1. **Hoe wordt het uurtarief berekend?** Klap open voor de formules en een rekenvoorbeeld.
2. **Opslaan** bewaart alles: alle tabbladen tegelijk.
3. **Werken met Excel (downloaden en uploaden)**.
4. De vijf tabbladen. Werk ze van links naar rechts af.

## Algemene gegevens invullen (tabblad 1)

1. Vul **Rente**, **Kosten per m² per jaar**, **Stroomprijs**, **Werkweken per jaar** en **Verwachte benutting van de capaciteit** in. Ze gelden voor alle machines.
2. Kies bij **Hoe wil je de overhead verwerken?** een van de drie: **Percentage bovenop machine + operator**, **Bedrag per jaar, verdeeld over alle productieve machine-uren** of **Beide**. Vul het bijbehorende veld in.
3. Wil je ook een verkooptarief zien, zet dan **Verkooptarief met winstopslag tonen** aan en vul de **Winstopslag** in. Het staat standaard uit.
4. Klik op **Opslaan**.

Op het plaatje hierboven: rente 5%, € 80 per m², € 0,25 per kWh, 46 werkweken, 80% benutting, overhead **Beide**: 5% en € 150.000 per jaar.

## Personeel invullen (tabblad 2)

1. Zet elke operator op een eigen regel: naam (of personeelsnummer), **Machinegroep**, bruto 4-wekensalaris, ploegentoeslag, vakantiegeld, werkgeverslasten en productieve uren. Productieve uren zijn de uren dat iemand echt werkt.
2. Een regel toevoegen doe je met **+** onder de tabel. Verwijderen: selecteer de regel en klik op het prullenbakje.
3. Onder de tabel zie je meteen de loonkosten per medewerker en per machinegroep.
4. Klik op **Opslaan**.

![Tabblad Personeel met de loonkosten per medewerker en per machinegroep](machine-uurtarieven-2.jpg)

### Voorbeeld

Medewerker 1 verdient € 3.000 per 4 weken:

- basisloon: 3.000 × 13 = € 39.000
- ploegentoeslag 10%: € 3.900
- vakantiegeld 8% (alleen over het basisloon): € 3.120
- werkgeverslasten 30% over die € 46.020: € 13.806
- totaal per jaar: € 59.826

De groep Draaien heeft drie medewerkers: samen € 179.529 en 4.100 uur. Dat is € 179.529 ÷ 4.100 = **€ 43,79 per uur**.

## Overhead optellen (tabblad 3)

1. Kijk eerst bij **Wat hoort er niet in?** Zo tel je niets dubbel.
2. Vul bij **Kostenposten** de bedragen per jaar in en kies per regel de verdeling: **Machine-uren** of **Materiaal**.
3. Vul bij **Indirect personeel per afdeling** een bedrag per afdeling in, of zet de mensen apart bij **Medewerkers (optioneel)**. Allebei tellen mee.
4. Vul bij **Materiaalverbruik** de inkoopwaarde van het materiaal per jaar in.
5. Onderaan kies je eventueel **Overnemen in machine-uurtarief**. Het bedrag over machine-uren komt dan in tabblad 1 te staan en alles wordt meteen opgeslagen.

![Tabblad Overhead met de kostenposten](machine-uurtarieven-3.jpg)

![De uitkomst van de overhead, per categorie en per afdeling](machine-uurtarieven-4.jpg)

### Voorbeeld

De totale overhead is € 566.626: € 443.288 gaat over de machine-uren en € 123.337 over het materiaal. Bij € 1.500.000 materiaal per jaar is de opslag 123.337 ÷ 1.500.000 = **8,2%**. In tabblad 1 staat in dit voorbeeld nog € 150.000. Pas na **Overnemen** zou dat € 443.288 worden.

## Machines invullen (tabblad 4)

1. Kies eventueel een **Machinegroep**. Zet **Ook plaatsen zonder groep** aan als je die ook wilt zien.
2. Vul per regel de gegevens in: aanschafprijs, restwaarde, levensduur, vloeroppervlak, vermogen, gemiddelde belasting, onderhoud, gereedschap, verzekering, overige kosten, productieve uren en **Operator per machine-uur** (1 = één operator per machine, 0,5 = één operator voor twee machines, 0 = onbemand). Scroll in de tabel naar rechts voor alle kolommen.
3. Laat **Productieve uren (handmatig)** leeg als de app ze zelf moet uitrekenen.
4. Je kunt een blok uit Excel plakken met **Ctrl+V**.
5. Klik op **Opslaan** voordat je een andere machinegroep kiest, anders ben je je wijzigingen kwijt.

![Tabblad Gegevens per bewerkingsplaats](machine-uurtarieven-5.jpg)

## De uitkomst bekijken (tabblad 5)

Bovenaan staan de machinekosten per jaar, de verwachte waarde per jaar en de gerealiseerde waarde (geboekte uren × tarief). Daaronder staat de tabel met alle ingevulde machines. Scroll naar rechts voor de overige kolommen.

![De tegels en de tabel met uitkomsten](machine-uurtarieven-6.jpg)

Kies onder **Opbouw per bewerkingsplaats** een machine om te zien waar het tarief uit bestaat. Scroll in die tabel naar beneden voor de overhead en de integrale kostprijs.

![De opbouw van het tarief van DR004](machine-uurtarieven-7.jpg)

### Voorbeeld: het uurtarief van DR004 (Sprint 65-1)

Ingevuld: aanschafprijs € 300.000, restwaarde € 30.000, levensduur 10 jaar, 30 m², 15 kW met 60% belasting, onderhoud € 9.000, gereedschap € 4.000, verzekering € 1.200, 1 operator.

Productieve uren: 60 uur per week × 46 weken × 80% = **2.208 uur**.

| Kostenpost | Som | Per jaar |
|---|---|---|
| Afschrijving | (300.000 − 30.000) ÷ 10 | € 27.000 |
| Rente | (300.000 + 30.000) ÷ 2 × 5% | € 8.250 |
| Ruimte | 30 m² × € 80 | € 2.400 |
| Energie | 15 kW × 60% × 2.208 uur × € 0,25 | € 4.968 |
| Onderhoud, gereedschap, verzekering | 9.000 + 4.000 + 1.200 | € 14.200 |
| **Totaal machine** | | **€ 56.818** |

| Per uur | Som | Bedrag |
|---|---|---|
| Machine-uurtarief | 56.818 ÷ 2.208 | € 25,73 |
| Operator | loon groep Draaien × 1 | € 43,79 |
| Machine + operator | 25,73 + 43,79 | € 69,52 |
| Overhead percentage | 5% van 69,52 | € 3,48 |
| Overhead bedrag | 150.000 ÷ 18.692 uur van alle ingevulde machines | € 8,02 |
| **Integrale kostprijs** | 69,52 + 3,48 + 8,02 | **€ 81,02** |

## Werken met Excel

1. Klap **Werken met Excel** open en klik op **Download Excel**. Je krijgt alle invoer van de pagina, ook wat je nog niet hebt opgeslagen.
2. Vul het bestand aan. Verander de namen van de tabbladen en de kolomkoppen niet.
3. Upload het bij **Excel uploaden**.
4. Zijn er alleen nieuwe gegevens, dan klik je op **Inlezen**. Zijn er ook andere waarden, dan zie je een lijst met "Nu" en "In Excel". Kies **Akkoord: vervangen en aanvullen** of **Alleen aanvullen (niets vervangen)**.
5. Controleer de tabbladen en klik op **Opslaan**. Toch niet? Klik op **Ingelezen Excel niet gebruiken**.

![Na het uploaden: de app vraagt akkoord voor een andere waarde](machine-uurtarieven-8.jpg)

![De ingelezen Excel is nog niet opgeslagen](machine-uurtarieven-9.jpg)

### Voorbeeld

In de Excel is de stroomprijs van 0,25 op 0,30 gezet en is er een medewerker bijgezet. De app toont het verschil in de stroomprijs en vraagt om akkoord.

**Let op:** heb je alleen bestaande waarden veranderd en niets nieuws toegevoegd, dan meldt de app nu ten onrechte "Niets nieuws gevonden in de Excel" en kun je niet vervangen. Verander die waarde dan op de pagina zelf.

## Goed om te weten

- Alle bedragen, namen en uren op de plaatjes zijn verzonnen voorbeelden. Het zijn geen echte cijfers van De Gier.
- Bedragen zijn exclusief btw. Een leeg vakje telt als 0.
- Alleen machines waar iets is ingevuld, staan in de uitkomst.
- Opslaan vervangt de vorige versie. Er is geen geschiedenis.
- Zet geen echte namen als dat niet hoeft: een personeelsnummer mag ook. De Excel bevat salarissen, dus deel hem alleen met mensen die dit mogen zien.
- De geboekte uren komen uit de import van AO_TIJDR.txt (het urenbestand uit Bemet, ons ERP-systeem) op de pagina Gegevensbeheer. De laatste 52 weken in dat bestand tellen mee; in het voorbeeld zijn dat er 13.
- De capaciteit per week (WeekCapa) staat vast in de app.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| Je hebt geen toegang tot deze pagina | Je hebt geen Finance-toegang | Vraag de beheerder |
| Nog niet te lezen in Supabase, en **Opslaan** is grijs | De opslag voor Finance is nog niet ingericht | Meld dit bij de beheerder |
| Nog geen gegevens ingevuld (tabblad 5) | Er is geen machine ingevuld | Vul tabblad 1, 2 en 4 in |
| Levensduur ontbreekt: geen afschrijving berekend | Aanschafprijs zonder levensduur | Vul de levensduur in |
| Restwaarde is hoger dan de aanschafprijs | Verkeerd bedrag | Controleer beide bedragen |
| Productieve uren onbekend | Geen uren en geen capaciteit of benutting | Vul de uren in, of werkweken en benutting |
| Loonkosten van de machinegroep ontbreken | Geen medewerker in die groep | Vul tabblad 2 aan |
| Geen productieve uren ingevuld (tabblad 2) | Bij die medewerker ontbreken de uren | Vul ze in; anders telt hij niet mee |
| Niets nieuws gevonden in de Excel, terwijl je iets veranderde | Fout in de app: alleen gewijzigde waarden worden niet aangeboden | Pas de waarde op de pagina zelf aan |
