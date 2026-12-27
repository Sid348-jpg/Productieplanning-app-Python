titel: Werkinstructie Assemblageplanning
pad: Assemblage › Assemblageplanning
lead: Je ziet wat de assemblage nog moet maken, per dag en per week. Je vinkt af hoe ver een order is, zodat iedereen dat ziet.

## Waarvoor gebruik je deze pagina

Deze pagina toont de assemblageorders uit Bemet (het bedrijfssysteem waar de orders in staan). Het is hetzelfde overzicht als de Excel "Draaitabel Assemblage - planning montage".

Wie doet wat:

- Iedereen met toegang tot de pagina kan de planning bekijken en printen.
- Afvinken mag de beheerder en wie het recht **Mag assemblage afvinken** heeft. Zonder dat recht zijn de vinkjes grijs.
- Orders volgen mag de beheerder en wie het recht **Mag orders volgen** heeft.
- Alleen de beheerder importeert de gegevens.

Zie je de pagina niet in het menu? Vraag de beheerder om je de pagina te geven.

## De pagina in één oogopslag

![Het tabblad Planning GW met zoekveld, tabbladen, printknop en tabel](assemblage-1.jpg)

1. **Laatst bijgewerkt**: wanneer de gegevens uit Bemet zijn ingelezen.
2. **Zoeken**: filtert alle tabbladen tegelijk op klant, artikel, omschrijving, project of order.
3. De vijf tabbladen:
   - **Planning GW**: motorreductoren (GW, GXP en verwante artikelen) die nog gemaakt moeten worden, per dag.
   - **Planning THG**: hetzelfde voor de THG-artikelreeksen.
   - **Overzicht GW**: alle open weken van de GW's, plus de speciale lak.
   - **Overzicht THG**: alle open weken van de THG-artikelen.
   - **Gereed GW**: wat van de GW's gereed is.
4. **Meldingen instellen**: eenmalig nodig als je orders volgt.
5. **Print op A3 (PDF)**: de tabel van dit tabblad als PDF.
6. De tabel. Schuif opzij om de dagen te zien. De vinkjes blijven links staan en de kopregel blijft bovenaan.

## De planning lezen

1. Kies het tabblad **Planning GW** of **Planning THG**.
2. Je ziet de orders die te laat zijn, die van deze week en die van de 4 weken erna.
3. Lees per regel in welke kolom het aantal staat. Een kolomkop zoals "wk 50 · do 10-12" is week 50 en donderdag 10 december.
4. Rechts staat het totaal per order, onderaan het totaal per dag.

![De hele tabel van Planning GW met vinkjes, orders en dagen](assemblage-2.jpg)

1. De vinkjes **Bouw**, **Spuit**, **Afbouw** en **Gereed**.
2. Het artikelnummer. Onderstreept betekent dat je erop kunt tikken om de order te volgen. Het belletje betekent dat jij deze order volgt.
3. De eerste dagkolom. Hier is dat week 49, dus te laat.
4. De totaalregel.

### Voorbeeld

Order 91001/001 van Klant Voorbeeld BV (P.GW40.VB1) staat in de kolom "wk 49 vr 04-12" met het aantal 3. Er zijn 4 stuks besteld en 1 is al gemaakt: 4 - 1 = 3 stuks nog te maken. Week 49 is voorbij, dus deze order is te laat.

De totaalkolom van alle GW-orders telt op tot 6 + 2 + 3 + 10 + 5 + 8 + 3 = 37 stuks.

De kolom **PM+TWS** toont de tandwielset (TWS) en de gekozen waarde van de potentiometer (PM). Bij order 91002/001 is dat "TWS 2 | 1 kΩ".

## Een order afvinken

1. Zoek de regel van de order.
2. Tik het vakje aan van de stap waar de order nu is. De hele regel krijgt de kleur van die stap. Iedereen ziet dat.
3. Ga je een stap verder, tik dan het volgende vakje aan. Er staat altijd maar één vinkje per regel aan.
4. Klopt het niet, tik dan het aangevinkte vakje nog eens aan. Het vinkje verdwijnt.

De stappen bij GW:

- **Bouw**: voormontage.
- **Spuit**: spuiten.
- **Afbouw**: eindmontage.
- **Gereed**: helemaal klaar en op de pallet voor logistiek.

Artikelen die niet gespoten worden hebben geen vakje **Spuit**. Dat zijn artikelnummers die beginnen met P.KL300, P.HO, P.MW, P.GWM of P.GXP.

### Voorbeeld

In het plaatje hierboven is order 91002/001 oranje: die is in de eindmontage (**Afbouw**). Order 91004/001 (P.GXP20.VB1) is blauw (**Bouw**) en heeft geen vakje **Spuit**.

## Werken met Planning THG

Op **Planning THG** zijn er twee vakjes: **Start** (je begint aan de order) en **Gereed** (de order is klaar). **Start** is alleen een markering. Er wordt geen order mee gestart.

![Het tabblad Planning THG met de vakjes Start en Gereed](assemblage-4.jpg)

### Voorbeeld

Order 92002/001 (P.THG25.VB1) heeft het vinkje **Start** en is blauw. Er zijn 20 stuks besteld en 8 gemaakt, dus er staat 12. Onderaan is het totaal van week 50 gelijk aan 12 + 6 = 18.

## Een order volgen

Je krijgt dan een melding op je telefoon of pc als er iets met de order gebeurt.

1. Tik op **Planning GW** of **Planning THG** op het onderstreepte artikelnummer.
2. Vink **Volg deze order** aan.
3. Klap **Meldingen instellen** open. Dit doe je maar één keer.
4. Abonneer je in de app ntfy (telefoon) of op ntfy.sh/app (pc) op je eigen kanaalnaam. Deel die naam niet: wie hem kent, kan meelezen.
5. Sluit het venster. Achter het artikelnummer staat nu een belletje.

![Het ordervenster met het vinkje Volg deze order en de uitleg over meldingen](assemblage-3.jpg)

1. **Volg deze order**.
2. **Meldingen instellen** met je eigen kanaalnaam.

Je krijgt een melding als de order gestart is (bij GW: **Bouw**, **Spuit** of **Afbouw** aangevinkt; bij THG: **Start**), als de leverdatum wijzigt en als de order gereed is. Na "gereed" stopt het volgen vanzelf.

### Voorbeeld

In de demo volg je order 91002/001 (P.GW10.VB1) van Kassenbouw Voorbeeld BV. Die staat daarom met een belletje in de tabel.

## De weekoverzichten bekijken

1. Tik op **Overzicht GW** of **Overzicht THG**.
2. Je ziet alle open weken, ook verder dan 4 weken vooruit.
3. Een vakje krijgt de kleur van het vinkje uit de planning. Dat gebeurt alleen als alle orders in dat vakje dezelfde stap hebben. Anders blijft het wit.
4. Onder **Overzicht GW** staat ook de tabel **Speciale lak** (artikelen die beginnen met P.LAK).

![Overzicht GW met de aantallen per week en de tabel Speciale lak](assemblage-5.jpg)

### Voorbeeld

Kassenbouw Voorbeeld BV heeft in week 50 6 stuks P.GW10.VB1. Het vakje is oranje, dus in **Afbouw**. Het totaal van week 50 is 6 + 8 = 14.

## Zien wat gereed is

1. Tik op **Gereed GW**.
2. Kies bij **Aantal weken terugkijken** hoeveel weken je wilt zien (standaard 4, van 0 tot 52).
3. Je ziet per dag hoeveel er gemaakt is.

![Gereed GW met vier weken terug](assemblage-6.jpg)

### Voorbeeld

Met 4 weken terug zie je week 47 tot en met 50: 5 + 8 + 2 + 6 = 21 stuks.

## Zoeken

1. Typ bij **Zoeken** een (deel van een) klant, artikel, omschrijving, project of order.
2. Druk op Enter of tik buiten het veld.
3. Alle tabbladen tonen nu alleen de passende orders. Maak het veld leeg om alles weer te zien.

![Zoeken op Kassenbouw laat twee orders over](assemblage-7.jpg)

## Printen

1. Kies het tabblad dat je wilt printen. Zoek eventueel eerst: de zoekopdracht geldt ook voor de print.
2. Tik op **Print op A3 (PDF)**. Je krijgt een PDF-bestand.
3. Open de PDF en print hem op A3 liggend.

**Planning GW** en **Planning THG** passen altijd op precies één A3. Is de tabel groot, dan wordt de hele afdruk verkleind. De kleuren van de overzichten worden niet meegeprint.

## Gegevens importeren (alleen de beheerder)

1. Ga naar **Gegevensbeheer**, tabblad **Importeren**.
2. Kies bij **Assemblageplanning importeren** de Bemet-export "Calc WerkVB" (CSV).
3. Lees de melding met het aantal regels en tik op **Importeren**. De oude planning wordt vervangen. De vinkjes blijven bewaard.

![Het blok om de assemblageplanning te importeren](assemblage-8.jpg)

## Kleuren en betekenis

| Kleur | Vinkje | Betekenis |
|---|---|---|
| Blauw | Bouw (GW) of Start (THG) | Voormontage, of begonnen aan de order |
| Paars | Spuit | Wordt gespoten |
| Oranje | Afbouw | Eindmontage |
| Groen | Gereed | Helemaal klaar, op de pallet voor logistiek |
| Wit | geen | Nog niets afgevinkt |

## Goed om te weten

- "Nog te produceren" is de seriegrootte min wat al gemaakt is. Regels die in Bemet verzonden, gefactureerd of afgesloten zijn, tellen niet mee.
- De week in de kolomkop komt van de datum "Productie gereed". De dag komt van de leverdatum.
- Een order zonder datum "Productie gereed" staat niet op Planning GW of THG. In de overzichten staat hij onder "Zonder datum".
- De gegevens zijn zo vers als de laatste import. Kijk bij **Laatst bijgewerkt**.
- Regels met **Gereed** worden ook op maandag, dinsdag en donderdag als melding verstuurd.
- Sommige gebruikers openen de pagina direct op **Planning THG**.
- De kolommen kun je niet verslepen, verbreden of sorteren.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Importeer de assemblage-export (opnieuw) via Gegevensbeheer." | Er zijn nog geen (goede) gegevens ingelezen | Vraag de beheerder om te importeren |
| "Geen orders." | Niets past bij dit tabblad of bij je zoekopdracht | Maak het zoekveld leeg |
| Geen vinkjes in de tabel | De vinkjes zijn nog niet ingericht of niet op te halen | Meld het aan de beheerder |
| De vinkjes zijn grijs | Je hebt het recht **Mag assemblage afvinken** niet | Vraag de beheerder |
| "Vinkje niet opgeslagen" | Het opslaan is mislukt | Probeer het opnieuw; blijft het, meld het |
| Je kunt niet op een artikelnummer tikken | Je hebt het recht **Mag orders volgen** niet | Vraag de beheerder |
| Een order ontbreekt op de planning | Hij ligt meer dan 4 weken vooruit of heeft geen datum | Kijk in het overzicht |
| Melding bij importeren dat kolommen ontbreken | Het verkeerde bestand is gekozen | Kies de export "Calc WerkVB" |
