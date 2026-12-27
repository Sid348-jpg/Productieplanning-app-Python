titel: Werkinstructie Stilstandkosten
pad: Finance › Stilstandkosten
lead: Hier zie je wat stilstand door storingen en onderhoud in euro's kost.

## Waarvoor gebruik je deze pagina

Je ziet welke machines en oorzaken het meeste geld kosten. De som is steeds: **werkuren stilstand × tarief per uur van de machine**. De meldingen komen uit de pagina Storingen & onderhoud, de tarieven uit Machine-uurtarieven. Alleen de beheerder en de collega's met Finance-toegang zien deze pagina. Je verandert hier niets.

## De pagina in één oogopslag

![De filters, de totalen en de grafiek per maand](stilstandkosten-1.jpg)

1. **Periode**: Dit jaar, Deze maand, Laatste 12 maanden of Alles.
2. **Tarief per uur**: welk tarief de app gebruikt.
3. **Machinegroep**: alle of één groep.
4. De totalen: alles, storing (ongepland) en onderhoud (gepland), met de werkuren.
5. Waarschuwing voor machines zonder uurtarief.
6. **Per maand**: de grafiek.

## Een periode en tarief kiezen

1. Kies de **Periode**. Alleen het deel van een storing binnen die periode telt.
2. Kies het **Tarief per uur**:
   - **Integrale kostprijs (machine + operator + overhead)**, de standaard;
   - **Machine + operator**;
   - **Alleen machine-uurtarief**.
3. Kies eventueel een **Machinegroep**.

### Voorbeeld

Dit jaar, met de integrale kostprijs: € 3.060 stilstandkosten. Daarvan is € 2.871 storing (45,5 werkuren) en € 190 onderhoud (28,4 werkuren). De totalen kunnen 1 euro verschillen door afronden.

## Zien welke machine het meeste kost

Onder **Per bewerkingsplaats** staat per machine het tarief, de uren en de kosten. De duurste staat bovenaan. Scroll naar rechts voor het totaal.

![Tabel per bewerkingsplaats](stilstandkosten-2.jpg)

Staat er bij het tarief niets ("None"), dan is er voor die machine nog geen uurtarief. De uren zie je wel, de kosten tellen niet mee. Vul het tarief in op **Machine-uurtarieven**.

## De meldingen bekijken

1. Ga naar **Per melding**.
2. Kies bij **Soort** storing, onderhoud of allebei.
3. Per regel zie je begin, eind, machine, oorzaak, werkuren en kosten. Een melding zonder eindtijd heet "nog open" en telt tot nu.

![Tabel per melding](stilstandkosten-3.jpg)

### Voorbeeld: de som van één storing

DR004 stond stil van maandag 23-11 08:15 tot dinsdag 24-11 06:15.

- Binnen het rooster valt maandag 08:15 tot 22:45 (14,5 uur) en dinsdag 06:00 tot 06:15 (0,25 uur): samen 14,75 uur.
- De pauze is over de dag verdeeld. Van de 16,75 uur van een lange dag wordt 14,75 uur gewerkt.
- Werkuren stilstand: 14,75 × 14,75 ÷ 16,75 = **13,0 uur**.
- Kosten: 13,0 × € 81,02 = **€ 1.052**.

### Voorbeeld: één van twee machines

DR0042 en DR0043 hebben elk twee machines. Stond er één stil, dan telt de helft. De storing aan de Star SR38 van 04-11 had 12,8 werkuren. De helft is 6,4 uur × € 51,82 = **€ 331**.

## Kleuren en betekenis

| Kleur in de grafiek | Betekenis |
|---|---|
| Rood | Storing (ongeplande stilstand) |
| Grijs | Onderhoud (geplande stilstand) |

## Goed om te weten

- Alle bedragen op de plaatjes zijn verzonnen voorbeelden. Het zijn geen echte cijfers van De Gier.
- Alleen werktijd telt: maandag tot en met donderdag 06:00 tot 22:45, vrijdag 06:00 tot 22:00. Nacht, weekend en vrije dagen tellen niet. In de laatste twee weken van het jaar is er alleen dagdienst.
- Gepland onderhoud in de toekomst telt nog niet mee.
- Meldingen en tarieven worden hooguit 5 minuten bewaard. Zie je een wijziging niet, wacht dan even of klik op **Gegevens verversen** (alleen beheerder).

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| Je hebt geen toegang tot deze pagina | Geen Finance-toegang | Vraag de beheerder |
| Geen stilstand in werktijd gevonden in deze periode | Niets gemeld, of alleen buiten werktijd | Kies een andere periode of groep |
| Geen uurtarief ingevuld voor: ... | Die machine heeft nog geen tarief | Vul het in op Machine-uurtarieven |
| De storingen zijn niet te lezen | De gegevens zijn niet bereikbaar | Probeer later, of meld het bij de beheerder |
| Kosten zijn veel lager dan verwacht | Geen tarief, of ander tarief of periode gekozen | Controleer de filters en de waarschuwing |
