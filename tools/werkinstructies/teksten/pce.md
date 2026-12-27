titel: Werkinstructie Procesefficiëntie (PCE)
pad: Kwaliteit › Procesefficiëntie (PCE)
lead: Hier zie je per productieorder hoeveel van de doorlooptijd echt aan het product is gewerkt, en welke stappen niet in de app zijn gestart.

## Waarvoor gebruik je deze pagina

PCE staat voor procesefficiëntie: de bewerkingstijd gedeeld door de doorlooptijd. Een lage PCE betekent dat een order vooral heeft gewacht.

Je ziet de pagina als de beheerder hem aan je account heeft gegeven. Je kijkt er alleen.

## De pagina in één oogopslag

![Het tabblad PCE met de filters, de tellers en de tegels per machinegroep](pce-1.jpg)

1. **Tabbladen**: **PCE** en **Overgeslagen stappen**.
2. **Filters**: **Periode** (standaard de laatste 3 maanden), **Machinegroep** en **Bewerkingsplaats**.
3. **Tellers**: de PCE van je keuze, het aantal orders en de gemiddelde wachttijd.
4. **Per machinegroep**: PCE, gemiddelde wachttijd en aantal orders per groep.

Lager op de pagina:

![Het onderste deel met PCE per week, de tijd op parkeerplaatsen en de lijst met orders](pce-2.jpg)

1. **PCE per week** van de laatste 12 weken. Op dit moment blijft dit vak leeg: de grafiek verschijnt niet.
2. **Tijd op parkeerplaatsen**: een schakelaar. Aan zie je hoe lang orders op de plekken van de plattegrond stonden.
3. **Sorteren**: **Slechtste PCE eerst**, **Beste PCE eerst**, **Langste wachttijd eerst** of **Ordernummer**.
4. **Orders**: één balk per order. Er staan er 25 tegelijk; met **Toon volgende 25** zie je meer.

## Een order bekijken

1. Kies eventueel filters en een sortering.
2. Tik op de balk van een order.
3. Je ziet het artikel, de route, de startdatum, de voorbereiding en per bewerking de tijden.
4. Zet **Volledige tijdlijn tonen** aan voor de balk en de tabel.

![Order 80015 opengeklapt met de volledige tijdlijn](pce-3.jpg)

### Voorbeeld: de PCE van order 80015

Deze order is gedraaid op DR0043 en daarna gewassen op WAS002.

1. Bewerkingstijd: 2:30 (draaien) + 0:53 (wassen) = **3:23**.
2. Wachttijd: 4,9 dg op materiaal + 0,2 dg + 0,4 dg = 5,5 dg. Eén werkdag (dg) is 14,75 uur, dus ongeveer 81:08 uur.
3. Tijd op de machine: 8:48 + 0:53 = 9:41.
4. Doorlooptijd: 0 dg voorbereiding + 81:08 + 9:41 = ongeveer 90:49 uur.
5. PCE: 3:23 ÷ 90:49 × 100 = **3,7%**.

Tijden staan als uren:minuten. De losse dagen zijn afgerond, dus narekenen geeft kleine verschillen.

## Tijd op parkeerplaatsen bekijken

1. Zet **Tijd op parkeerplaatsen** aan.
2. Per plek zie je het aantal plaatsingen, hoeveel orders er nu staan, de gemiddelde tijd en de langste tijd.

In het voorbeeld staan er 5 orders bij **Materiaal binnen**, gemiddeld 1,4 dg. Deze tijd telt nog niet mee in de PCE. De tabel gaat hooguit 90 dagen terug.

## Overgeslagen stappen bekijken

Een stap is overgeslagen als hij niet in de app is gestart, terwijl de order wel verder is gegaan. Het gaat om Wassen, Afpersen, Brootsen en de Donau (BN001 en BN002).

1. Klik op het tabblad **Overgeslagen stappen**.
2. Kies bij **Periode**: **7 dagen**, **30 dagen** (standaard), **90 dagen** of **Alles**.
3. Kies eventueel een **Operator**.
4. De nieuwste staat bovenaan.

![Het tabblad Overgeslagen stappen met één gemiste brootsstap](pce-4.jpg)

### Voorbeeld

Order 80032/001 (artikel F.1008.10) is bij het brootsen (BR001) niet gestart, maar het wassen op WAS002 is wel gestart. Het vak toont 19-11 08:00, 19 dagen geleden, operator Piet Voorbeeld.

Start je zelf een order terwijl zo'n eerdere stap nog open staat, dan krijg je een rode waarschuwing. Start eerst die stap, of vul een reden in. Ook met een reden blijft de stap als overgeslagen tellen.

## De lijst Controle

De lijst met orders die niet (volledig) zijn afgerond staat niet op deze pagina. Hij staat bij **Gegevensbeheer**, tabblad **Controle**, en is alleen voor de beheerder.

## Kleuren en betekenis

| Kleur | PCE |
|---|---|
| Groen | 60% tot en met 100% |
| Oranje | 40% tot 60% |
| Rood | lager dan 40% |
| Paars in de lijst, bruin op de tegels | hoger dan 100% |
| Grijs | niet te berekenen |

| Kleur in de tijdlijn | Betekenis |
|---|---|
| Grijs | invoer order (voorbereiding) |
| Licht oranje | wachten op materiaal |
| Donker oranje | wachttijd |
| Licht blauw | tijd op de machine |
| Donker blauw | bewerkingstijd |

## Goed om te weten

- Bewerkingstijd = insteltijd + cyclustijd × alle onderdelen (goed en afkeur). Bij wassen is het de tijd van starten tot stoppen.
- Alles met hetzelfde nummer vóór de "/" is één order.
- Alleen tijd binnen het rooster telt: maandag tot en met donderdag 06:00 tot 22:45, vrijdag tot 22:00, met 2 uur pauze per dag. Vrije dagen, nachten en weekenden tellen niet. Ingevulde onbemande uren tellen wel. De laatste 2 weken van het jaar geldt alleen de dagdienst.
- Zonder inkoopgegevens rekent de app met hooguit 6 werkdagen voorbereiding. Bij Frezen is er geen voorbereiding: alles is wachttijd.
- Met een filter op groep of machine tel je alleen die stappen mee.
- Wassen, Afpersen en Brootsen kun je niet kiezen in de filters en hebben geen eigen tegel. Bij **Alle groepen** tellen ze wel mee in de order.
- Een order verschijnt alleen als de start en stop zijn vastgelegd en de insteltijd en cyclustijd bij het gereedmelden zijn ingevuld.
- De gegevens komen uit de starts en gereedmeldingen in de app, en uit de imports van orders en inkoop.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Geen orders gevonden in deze selectie..." | Geen afgeronde orders met insteltijd en cyclustijd. | Kies een langere periode of **Alle groepen**. |
| "Startdatum onbekend" bij een order | De order heeft geen startdatum in de imports. | Meld het bij de beheerder. |
| "De inkoopdatums konden niet ... worden gehaald" | De inkoopgegevens zijn niet bereikbaar. De app rekent met de standaardtijd. | Meld het bij de beheerder. |
| "Nog geen orders op de parkeerplaatsen gezet in deze periode." | Er is in die periode niets geplaatst. | Kies een langere periode. |
| "Geen overgeslagen stappen in deze periode." | Er is niets gemist. | Niets. |
