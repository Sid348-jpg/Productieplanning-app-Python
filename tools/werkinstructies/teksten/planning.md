titel: Werkinstructie Productieplanning
pad: Verspaning › Productieplanning
lead: Hier zie je per machine welke bewerkingen gepland staan en hoe vol de weken zijn. Vanaf deze pagina start, stop en meld je orders gereed.

## Waarvoor gebruik je deze pagina

Je gebruikt de Productieplanning om te zien wat er op welke machine moet gebeuren. In de werkplaats boek je hier ook je werk: starten, stoppen, afkeur invullen en gereedmelden. Die boekingen gebruikt de app voor de status, de doorlooptijd en de kengetallen.

- Wie de pagina van de beheerder toegewezen heeft gekregen, kan hem bekijken en orders starten.
- Orders stoppen kan alleen met het recht "mag stoppen" (en de beheerder).
- De beheerder kan daarnaast de prio aanpassen en boekingen wijzigen of verwijderen.

Een **bewerking** is één stap van een productieorder op één machine. Status en gereedmelding gelden per bewerking, niet voor de hele order.

## De pagina in één oogopslag

![De Productieplanning, met de machinegroep Vertanden gekozen](planning-1.jpg)

1. **Laatst bijgewerkt**: wanneer de weekplanning voor het laatst uit Bemet (het bedrijfssysteem) is ingelezen.
2. De machines die nu stilstaan door een **storing** of **onderhoud**, en machines met een melding die wel doordraaien.
3. **Capaciteit per week**: per machinegroep of machine een kaart met een balk per week.
4. De filters **Machinegroep**, **Machine** en **Zoeken**.
5. **Klaar om te vertanden**: alleen bij de groep Vertanden.
6. Per machine een kaart met een tegel per bewerking. Tik op een tegel om het venster **Order starten / stoppen** te openen.

## Capaciteit per week lezen

1. Zoek de kaart van de machinegroep. Kies je bij de filters een groep, dan zie je een kaart per machine.
2. Lees bovenaan de kaart de capaciteit per week en de achterstand.
3. Lees per week de geplande uren en het percentage. De huidige week staat in rood: **Wk 50 (nu)**.
4. De rand en de lamp van de kaart tonen de zwaarste kleur van die kaart.

![De capaciteitskaarten van de eerste vier machinegroepen](planning-2.jpg)

1. De betekenis van de kleuren.
2. Wat er nu stilstaat of een melding heeft.
3. Naam, capaciteit en achterstand van de groep.
4. Geplande uren en bezetting van deze week.

**Achterstand** is alles wat in een week vóór de huidige week gepland staat.

Een storing of onderhoud gaat van de beschikbare uren van die week af. Het percentage is dan hoger dan uren gedeeld door capaciteit.

### Voorbeeld

- Eisele - Emag, week 50: 30 uur gepland en 105 uur capaciteit. De som is 30 / 105 x 100% = 29%.
- Frezen, week 50: 68 uur gepland en 300 uur capaciteit. Zonder storing zou dat 23% zijn. Er staat 33%, omdat H50-1 en H50-2 in storing zijn en er dus minder uren beschikbaar zijn.
- Draaien heeft een rode rand: er is 8,0 uur achterstand.

## Filteren op groep, machine of zoekwoord

1. Kies bij **Machinegroep** een groep.
2. Kies eventueel bij **Machine** één machine.
3. Typ bij **Zoeken** een artikelnummer, productienummer of deel van de omschrijving.

Groep en machine gelden voor de capaciteitskaarten én de tegels. Zoeken geldt alleen voor de tegels.

Kom je via **Order starten** of **Order stoppen** op het Dashboard, dan staan groep en machine al goed. Je ziet dan een aanwijzing om op de regel van de order te tikken.

![Gefilterd op de groep Draaien en de machine Sprint 65-2/3](planning-3.jpg)

1. Machinegroep.
2. Machine.
3. Zoeken.
4. Een bewerking waarvan uren naar een eerdere week zijn geschoven.

### Voorbeeld

Order 90020/001 is te groot voor week 51: één bewerking mag maximaal 60 uur per week krijgen. Van de 70 uur staan er 60 in week 51 en zijn er 10 naar week 50 gehaald. Op de tegel staat **10,0 u naar voren uit Wk 51**.

Dit naar voren halen geldt voor machines van 60 uur per week (niet de reservemachine) en voor Sprint 65-2/3 en Star SR38 (samen 120 uur). Het verandert alleen wat je hier ziet, niet de planning in Bemet. Past het nergens, dan komt het in de huidige week met het label **Niet op tijd haalbaar**.

## Een ordertegel lezen

![De machinekaart van Sprint 65-1 nadat er een order is gestopt en een stap is overgeslagen](planning-4.jpg)

1. De machine: geplande uren en de betekenis van de lamp.
2. Artikelnummer, omschrijving en productieorder.
3. De labels rechts: hier **Prio 1** en de status **Gestopt 50/200**.
4. De blokjes onderaan: uren per week en **Start volgend** (de startdatum van de volgende stap).
5. Het rode label **BR001** met waarschuwingsteken: een stap van deze order is overgeslagen.

De gekleurde streep links heeft de kleur van de status. Een tegel zonder statuslabel is gepland en nog niet gestart.

### Voorbeeld

Bij order 90002/001 zijn 50 van de 200 stuks gemaakt. Er staat 16,0 uur gepland in week 50.

## Een order starten

1. Tik op de tegel van de bewerking.
2. Kies bij **Operator** je naam, of typ een nieuwe naam.
3. Controleer de **machine**. Draai je op een andere machine, kies die dan. Bij Sprint 65-2/3 en Star SR38 moet je zelf de machine kiezen.
4. De **starttijd** staat op nu. Ben je later dan de echte start, gebruik dan **−1 uur**, **−5 min**, **+5 min** of **Nu**, of vul de datum en tijd zelf in.
5. Tik op **Start order**.

![Het venster om order 90009/001 te starten op de Emag VL100](planning-5.jpg)

1. Operator.
2. Machine.
3. Datum en tijd van de start.
4. Start order.

De tegel krijgt daarna de status **In productie**. De starttijd mag niet in de toekomst liggen. Op de freesmachines mogen meerdere orders tegelijk lopen, op de andere machines één.

### Voorbeeld

Jan Voorbeeld start order 90009/001 (artikel F.1009.10) op DR001 - Emag VL100, op 08-12-2026 om 10:15.

## Een order starten als een stap is overgeslagen

Stappen als wassen, afpersen en brootsen (en de Donau-machines) moet je in de app starten en stoppen. Is zo'n eerdere stap niet gestart, dan krijg je een rode waarschuwing.

1. Start en stop eerst de overgeslagen stap als die nog moet gebeuren.
2. Kan dat niet, vul dan **Reden overgeslagen stap** in.
3. Tik op **Start order**.

![De waarschuwing bij het wassen van order 90010/001](planning-6.jpg)

1. De waarschuwing met de stap die niet gestart is.
2. De reden. Zonder reden kun je niet starten.
3. Start order.

De stap telt daarna nog steeds als overgeslagen. Alle tegels van deze order krijgen het rode label met de stap. De lijst met overgeslagen stappen staat op de pagina Procesefficiëntie (PCE); PCE is de verhouding tussen bewerkingstijd en doorlooptijd.

### Voorbeeld

Bij order 90010/001 is brootsen (BR001) niet gestart. Sara Voorbeeld start het wassen toch, met de reden "Voorbeeld: brootsen is niet geboekt".

## Een order stoppen die niet gereed is

1. Tik op de tegel met de status **In productie**.
2. Tik onder **Loopt nu** op **Stop order**.
3. Heeft de machine zonder operator doorgedraaid, vink dan **Onbemand gelopen** aan en vul het aantal uren in.
4. Bij **Is de order gereed?** tik je op **Nee**.
5. Kies wat je invult: het totaal van alle keren samen, of alleen deze keer.
6. Vul het **aantal stuks** in (0 mag ook).
7. Tik op **Stop order (niet gereed)**.

![Order 90002/001 stoppen omdat hij nog niet gereed is](planning-7.jpg)

1. Onbemand gelopen.
2. Kies of je het totaal invult of alleen deze keer.
3. Het aantal stuks.
4. Stop order (niet gereed).

De stoptijd is het moment waarop je stopt. Je kunt de order later opnieuw starten.

### Voorbeeld

Piet Voorbeeld startte order 90002/001 om 07:15. Hij stopt en vult **Alleen deze keer**: 50 in. Op de tegel staat daarna **Gestopt 50/200**.

Stel dat er later nog 30 stuks bij komen. Dan vul je bij "alleen deze keer" 30 in, of bij "totaal" 80. Een totaal dat lager is dan wat al gemeld is, weigert de app.

## Een order gereedmelden met afkeur en meetrapport

1. Tik op de tegel, dan op **Stop order** en bij **Is de order gereed?** op **Ja**. Het venster **Afkeur en gereedmelden** opent.
2. Controleer **Operator** en **Machine**.
3. Kies wie de **1e productcontrole** heeft gedaan.
4. Vul het **aantal goede producten** in.
5. Was er afkeur, kies per regel een **oorzaak** en een **aantal**. Meer oorzaken voeg je toe met **Nog een oorzaak toevoegen**. Geen afkeur? Laat de regel leeg.
6. Vul de **insteltijd** in minuten en de **cyclustijd per stuk** in seconden in.
7. Kies de **insteller** (wie de machine heeft ingesteld).
8. Voeg bij **Meetrapporten** de bestanden toe.
9. Laat **Order gereedmelden** aangevinkt en tik op **Opslaan**.

![Het venster Afkeur en gereedmelden van order 90003/001, ingevuld](planning-8.jpg)

1. Aantal goede producten.
2. Nog een oorzaak toevoegen. Daaronder staat het totaal aan afkeur.
3. Insteltijd, met ernaast de cyclustijd.
4. Het meetrapport.
5. Order gereedmelden.
6. Opslaan.

Dit venster sluit alleen met **Opslaan** of **Annuleren**. Na Opslaan krijgt de tegel de status **Order Gereed**: de tegel wordt licht en het artikelnummer is doorgestreept.

Let op: je hebt de order dan al gestopt. Kies je **Annuleren**, dan blijft hij gestopt en is hij niet gereedgemeld.

### Voorbeeld

Order 90003/001: 148 goed en 2 afkeur door "Instellen machine". De som is 2 / (148 + 2) x 100% = 1,3%. Insteltijd 90 minuten, cyclustijd 420 seconden per stuk.

## Wassen gereedmelden

1. Start en stop het wassen zoals elke order.
2. Antwoord bij **Is de order gereed?** met **Ja**. Je krijgt het korte venster **Wassen gereedmelden**.
3. Controleer de **operator** en vul het **aantal gewassen producten** in (meer dan 0).
4. Tik op **Opslaan**.

![Het korte venster om het wassen van order 90010/001 gereed te melden](planning-9.jpg)

Bij wassen vul je geen afkeur, insteltijd of meetrapport in. De cyclustijd rekent de app zelf uit: de tijd van alle starts en stops samen, gedeeld door het aantal producten.

### Voorbeeld

Sara Voorbeeld meldt 80 gewassen producten voor order 90010/001. Zou het wassen samen 40 minuten hebben geduurd, dan is de cyclustijd 2400 / 80 = 30 seconden per stuk.

## Prio aanpassen (beheerder)

**Prio** geeft per machine de drie bewerkingen aan die eerst moeten. De app kiest zelf: eerst achterstand, daarna artikelen met voorraad 0 of minder, onder het minimum en precies op het minimum. Bij gelijke stand gaat de vroegste **Start volgend** voor.

1. Tik op de tegel.
2. Kies onder **Prio op deze machine**: **Automatisch**, **Prio 1**, **Prio 2**, **Prio 3** of **Geen prio**.
3. Tik op **Prio opslaan**. Die knop verschijnt pas als je iets anders kiest.

![De prio van order 90010/001 wordt op Prio 1 gezet](planning-10.jpg)

1. De keuzes.
2. Prio opslaan.

Kies je een plek, dan schuiven de andere op. **Geen prio** haalt de bewerking uit de rij. **Automatisch** wist je eigen aanpassing.

### Voorbeeld

Order 90010/001 heeft nu Prio 2 op Sprint 65-1, omdat de voorraad van het artikel onder het minimum is. Sla je **Prio 1** op, dan komt deze order bovenaan in de rij.

## Klaar om te vertanden

Ligt het materiaal van een order op een parkeerplaats vertanden (op de plattegrond van het Dashboard), dan krijgt de volgende bewerking het label **Materiaal ligt klaar** met hoe lang al.

1. Kies bij **Machinegroep** eventueel **D - Vertanden**.
2. Kijk in het blok **Klaar om te vertanden**: de bovenste is het meest dringend.
3. Tik op de tegel en start de order.

![De lijst met orders waarvan het materiaal klaarligt](planning-11.jpg)

De volgorde is: achterstand eerst, daarna voorraad (0 of minder, onder minimum, op minimum, de rest), daarna de vroegste **Start volgend**. Gestarte, gestopte en gereed gemelde bewerkingen staan niet in de lijst.

### Voorbeeld

Er staan 2 orders klaar. Order 90001/001 ligt er 3 dagen en 5 uur, voor de P200. Order 90002/001 ligt er 1 dag en 5 uur, voor de P90.

## Boekingen wijzigen of verwijderen (beheerder)

1. Tik op de tegel van de bewerking.
2. Zet onderaan **Boekingen wijzigen of verwijderen (beheerder)** aan.
3. Kies bij de juiste boeking **Wijzigen** en daarna **Opslaan**, of kies **Verwijderen** en bevestig met **Ja, verwijderen**.

![De boekingen van order 90001/001 op de Sprint 65-2](planning-12.jpg)

1. De schakelaar.
2. Een start/stop-boeking wijzigen.
3. Een gereedmelding of afkeurregistratie verwijderen.

Bij een start/stop-boeking kun je machine, operator, start, stop en onbemande uren aanpassen. Bij een gereedmelding ook de controleur, aantallen, afkeur, tijden en meetrapporten. De stoptijd moet na de starttijd liggen.

### Voorbeeld

Voor order 90001/001 zie je de start op 04-12-2026 07:15, de stop op 05-12-2026 05:15, en de gereedmelding met 118 goed en 2 afkeur.

## Een gereedmelding verwijderen (beheerder)

1. Tik op de tegel met de status **Order Gereed**.
2. Tik op **Gereedmelding verwijderen**.
3. Kies wat de status daarna moet zijn: **Terug naar Gepland** of **Weer In productie**. Deze keuze zie je alleen als er een start van de bewerking is.
4. Tik op **Ja, verwijderen**.

![De waarschuwing en de keuze bij het verwijderen van een gereedmelding](planning-13.jpg)

1. Wat er verdwijnt: aantallen en meetrapporten. Dit kun je niet terugdraaien.
2. De status daarna.
3. Ja, verwijderen.

Bij **Weer In productie** gaat de laatste start weer lopen. De tijd tot je opnieuw stopt, telt als productietijd. Dit kan niet als er al een andere order op die machine loopt.

### Voorbeeld

Verwijder je de gereedmelding van order 90001/001 met **Terug naar Gepland**, dan verdwijnen de 118 goede en 2 afgekeurde stuks en het meetrapport. De oude boeking telt niet meer mee voor de status.

## Een order volgen

Volgen kan alleen als je het recht "Mag orders volgen" hebt (of beheerder bent).

1. Tik op de tegel en vink **Volg deze order** aan.
2. Open **Meldingen instellen** en abonneer je eenmalig op jouw eigen kanaal in de app ntfy (telefoon) of op ntfy.sh/app (pc).

![Het vinkje Volg deze order met de uitleg over meldingen](planning-14.jpg)

1. Volg deze order.
2. Meldingen instellen.

Je krijgt een melding als de order voor het eerst wordt gestart, als de leverdatum wijzigt en als hij gereed is. "Gereed" betekent hier: niet meer open in Bemet. Daarna stopt het volgen. Deel de naam van je kanaal niet.

### Voorbeeld

Vink je order 90012/001 aan, dan krijg je bericht zodra die order voor het eerst op een machine wordt gestart.

## Kleuren en betekenis

| Waar | Kleur of label | Betekenis |
|---|---|---|
| Balk capaciteit | groen | onder 85% |
| Balk capaciteit | oranje | 85 tot en met 100% |
| Balk capaciteit, rand | rood | boven 100% of achterstand |
| Balk capaciteit | grijs, "machine stil" | de hele week stil |
| Status | groen **In productie** | loopt nu |
| Status | roze **Gestopt** | gestopt, niet gereed |
| Status | rood **Storing** | de machine heeft nu een storing |
| Status | blauw **Onderhoud** | onderhoud nu, of nog gepland deze week |
| Status | lichtblauw, doorgestreept **Order Gereed** | gereedgemeld |
| Plek | **Materiaal binnen**, **Parkeerplaats wassen** enzovoort | waar het materiaal op de plattegrond ligt |
| Plek | paars **Materiaal ligt klaar** | ligt klaar om te vertanden |
| Prio | rood, oranje, geel | Prio 1, 2 en 3 |
| Label | rood, met waarschuwingsteken | overgeslagen stap |
| Blokje | geel | uren in de huidige week |
| Blokje | oranje | uren naar voren gehaald |
| Blokje | rood | achterstand of niet op tijd haalbaar |
| Lamp machinekaart | rood / blauw / oranje | storing / onderhoud / melding, draait door |
| Lamp machinekaart | groen / roze / grijs | in productie / order gestopt / niets gestart |

## Goed om te weten

- De planning komt uit de weekplanning van Bemet en is zo vers als de datum bij **Laatst bijgewerkt**. Wat je in de app boekt, zie je meteen.
- Bemet blijft leidend voor leverdatums. Gereedmelden in de app verandert niets in Bemet.
- Een reservemachine (Sprint 50) telt met 0 uur capaciteit. Alles wat daarop staat, weegt extra mee bij de groep.
- Een storing of onderhoud dat begonnen is, stopt de lopende orders op die machine automatisch.
- Alleen tijd binnen het werkrooster telt als tijd op de machine (niet 's nachts, in het weekend of op vrije dagen). Onbemande uren die je invult, tellen erbij.
- Het venster blijft open als de pagina opnieuw laadt (bijvoorbeeld op de telefoon). Het sluit na een gelukte actie, met het kruisje of door ernaast te tikken. Het venster voor afkeur en wassen sluit alleen met **Opslaan** of **Annuleren**.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Er is nog geen weekbezetting geïmporteerd." | De weekplanning is nog niet ingelezen. | Vraag de beheerder om te importeren. |
| "Geen bewerkingen gevonden met deze filters." | De filters of het zoekwoord passen nergens bij. | Kies **Alle machinegroepen** en maak **Zoeken** leeg. |
| "Op machine ... loopt al een order. Stop die eerst." | Er loopt al een order op die machine. | Stop eerst die order, of kies een andere machine. |
| "Je mag geen orders stoppen. Dat doe je op de tablet." | Je hebt het stoprecht niet. | Stop op de tablet, of vraag de beheerder om het recht. |
| "Vul de reden in waarom de stap is overgeslagen." | Een eerdere stap is niet gestart. | Boek die stap eerst, of vul de reden in. |
| "Het totaal (...) is lager dan wat er eerder al gemeld is (...)." | Je koos "totaal" maar vulde alleen deze keer in. | Kies **Alleen deze keer** of pas het getal aan. |
| "Vul bij gereedmelden de werkelijke insteltijd en cyclustijd in." | Een van beide is leeg. | Vul beide in. |
| "Instellen machine: maximaal 3 delen." | Meer dan 3 stuks bij die oorzaak. | Zet de rest bij de juiste oorzaak. |
| Je ziet het getal niet in het vakje **Aantal** bij afkeur. | Het vakje is smal. | Controleer het **Totaal afkeur** onder de knop **Nog een oorzaak toevoegen**. |
| "Volgen kan niet: deze order staat niet bij de open orders uit Bemet." | De order staat niet open in Bemet. | Volgen is niet nodig of niet mogelijk. |
| "Er is niets gewijzigd. ..." (beheerder) | De database staat wijzigen niet toe. | Controleer de rechten met wie de database beheert. |
