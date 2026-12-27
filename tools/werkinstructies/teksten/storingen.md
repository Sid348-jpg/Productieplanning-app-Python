titel: Werkinstructie Storingen & onderhoud
pad: Onderhoud › Storingen & onderhoud
lead: Hier meld je dat een machine stilstaat of iets mankeert, en houd je bij wanneer hij weer draait.

## Waarvoor gebruik je deze pagina

Je legt drie soorten vast: **ongeplande stilstand** (een storing), **geplande stilstand** (onderhoud) en een **melding** (er is iets, maar de machine draait door). De planning en de status van orders gebruiken deze gegevens.

Iedereen met toegang tot de pagina kan meldingen bekijken. Melden, bijwerken en verwijderen kan alleen wie daarvoor is aangewezen.

## De pagina in één oogopslag

![De pagina met de tellers, filters, meldknop en open meldingen](storingen-1.jpg)

1. **Tellers**: dagen ongeplande stilstand, dagen geplande stilstand en het aantal open meldingen.
2. **Filters**: **Periode**, **Machinegroep** en **Bewerkingsplaats**.
3. **+ Stilstand of melding**: een nieuwe melding maken.
4. **Kaartje** van een melding. Onder **Open meldingen** staan de lopende, verder naar beneden **Afgesloten meldingen**.

## Stilstand of een melding doorgeven

1. Klik op **+ Stilstand of melding**.
2. Kies de **Bewerkingsplaats**. Bij DR0042 en DR0043 kies je ook de **Machine**, of **Beide**.
3. Kies de **Soort**: **Ongeplande stilstand**, **Geplande stilstand** of **Melding (draait door)**.
4. Kies de **Oorzaak**. Bij een melding typ je die zelf.
5. Vul de **Omschrijving** in.
6. Controleer **Start** (datum en tijd, in stappen van 5 minuten).
7. Weet je het einde al, vink dan **Eindtijd al bekend (bijv. gepland onderhoud)** aan en vul die in. Bij een melding heet dit vinkje **Al opgelost (eindtijd invullen)**.
8. Kies je naam bij **Gemeld door** en de **Status**.
9. Voeg eventueel foto's of een monteursrapport toe.
10. Klik op **Melden**. Met **Annuleren** sluit je zonder opslaan.

![Het venster Stilstand of melding ingevuld voor DR004](storingen-2.jpg)

### Voorbeeld

Je meldt op DR004 een ongeplande stilstand, oorzaak Machinestoring, vanaf 10:15. Na **Melden** staat er dat order 90002/001 automatisch is gestopt. Het aantal open meldingen gaat van 4 naar 5.

![De groene bevestiging met de automatisch gestopte order](storingen-3.jpg)

1. De bevestiging noemt elke order die de app heeft gestopt.

**Gepland onderhoud** meld je op dezelfde manier, met **Geplande stilstand**. Ligt de start in de toekomst, dan stoppen er bij het melden nog geen orders. Een **melding (draait door)** stopt nooit orders.

## Doorgeven dat de monteur geregeld is

1. Zoek het kaartje met status **Open**.
2. Vink **Monteursinzet geregeld** aan.
3. De status wordt meteen **In behandeling**. Terugzetten kan alleen via **Bijwerken**.

![Het kaartje van FR002 met het vinkje en de knop Bijwerken](storingen-4.jpg)

1. **Monteursinzet geregeld**
2. **Bijwerken**

## Een melding bijwerken of oplossen

1. Klik op het kaartje op **Bijwerken**.
2. Pas aan wat nodig is: soort, oorzaak, omschrijving, status of foto's.
3. Draait de machine weer, zet **Status** op **Opgelost**.
4. Vink zelf **Machine draait weer (eindtijd invullen)** aan en controleer de eindtijd. Bij een melding heet het **Opgelost (eindtijd invullen)**.
5. Klik op **Opslaan**.

![Het venster Melding bijwerken met status Opgelost en een eindtijd](storingen-5.jpg)

Een melding weghalen (bijvoorbeeld een vergissing) doe je met **Deze melding verwijderen** en daarna **Verwijderen**. De foto's gaan dan ook weg.

## Gestopte orders hervatten

Zet je een melding op **Opgelost**, of verwijder je hem, dan vraagt de app wat er met de automatisch gestopte orders moet gebeuren.

1. Kies per order:
   - **Hervatten op** dezelfde machine;
   - **Al verplaatst naar een andere machine**, en kies die machine. De order verhuist dan ook in de planning;
   - **Niet hervatten (blijft Gestopt)**.
2. Controleer **Starttijd hervatten**. Die mag niet in de toekomst liggen.
3. Klik op **Opslaan**. Met **Niets doen** blijven alle orders gestopt; je kunt ze later vanuit de planning starten.

![Het venster Gestopte orders hervatten met order 90014/001](storingen-6.jpg)

### Voorbeeld

FR002 is opgelost. Order 90014/001 was om 06:15 gestopt. Je laat **Hervatten op FR002** staan, starttijd 10:15, en klikt op **Opslaan**. De app bevestigt dat de order is hervat.

## Kleuren en betekenis

| Lamp en rand | Betekenis |
|---|---|
| Rood (Ongepland) | storing, machine staat stil |
| Blauw (Gepland) | onderhoud, machine staat stil |
| Oranje (Melding) | er is iets, machine draait door |
| Grijs | opgelost |

| Status | Betekenis |
|---|---|
| Open | gemeld, nog niet geregeld |
| In behandeling | er wordt aan gewerkt |
| Opgelost | klaar, met een eindtijd |

## Goed om te weten

- Bij een open of lopende stilstand stopt de app de orders die op die machine lopen. De stoptijd is de begintijd van de stilstand, maar niet vóór de start van de order.
- Kies je bij DR0042 of DR0043 één machine, dan staat alleen die stil.
- Zonder eindtijd rekent de planning dat de machine tot het einde van deze week stilstaat.
- Dagen stilstand zijn gewone dagen van 24 uur, ook nacht en weekend. Voorbeeld: FR002 van 06:15 tot 10:15 is 4 uur, dus 0,2 dagen.
- De tellers tellen alleen de dagen binnen de gekozen periode, tot nu. Open meldingen zie je altijd, ongeacht de periode.
- Een melding (draait door) telt niet als stilstand en verlaagt de capaciteit niet. Hij staat wel oranje boven de planning.
- Rood bij Wekelijks onderhoud maakt hier vanzelf een storing aan. Je ziet "Wekelijks onderhoud (rood)" in de omschrijving.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| Geen knop **+ Stilstand of melding** | Jij mag niet melden. | Vraag de beheerder, of geef het door aan iemand die wel mag. |
| "Kies een bewerkingsplaats." of "Vul een omschrijving in." | Een verplicht veld is leeg. | Vul het veld in. |
| "Vul bij Opgelost de eindtijd in." | Het eindtijd-vinkje staat niet aan. | Vink het aan en vul de tijd in. |
| "De eindtijd moet na de starttijd liggen." | Het einde is gelijk aan of eerder dan de start. | Pas de eindtijd aan. |
| "op ... loopt al een order; stop die eerst" | Bij hervatten is de machine al bezet. | Stop die order en start daarna vanuit de planning. |
| "Niet alle lopende orders konden gestopt worden" | Stoppen is voor een order mislukt. | Stop die order zelf. |
