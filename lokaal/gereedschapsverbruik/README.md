# Gereedschapsverbruik (lokaal programma)

Leest elke week de export van de Gühring TM-kast in en laat zien hoeveel
gereedschap we verbruiken en wat het kost. Draait op je eigen computer,
los van de online app. De gegevens (met prijzen) blijven op de computer
en gaan niet naar GitHub of Supabase.

Werking en regels: [skill](../../Skills/tool-consumption.md) en
[regels](../../Rules/tool-consumption.md).

## Eenmalig installeren (Windows)

1. Installeer Python (3.10 of nieuwer) van https://www.python.org/downloads/.
   Vink bij de installatie **"Add python.exe to PATH"** aan.
2. Zet deze map (`lokaal/gereedschapsverbruik`) op je laptop, bijvoorbeeld
   via GitHub Desktop of "Download ZIP" van de branch.
3. Dubbelklik op **`start.bat`**. De eerste keer installeert het programma
   zichzelf (een paar minuten). Daarna opent de browser vanzelf op
   http://localhost:8510.

Mac/Linux: start met `start.sh`.

## Elke week

1. Dubbelklik op `start.bat`.
2. Tabblad **Inlezen**: kies de export van de kast (bijv. `30-11-2026.xlsx`).
3. Controleer de week (voorstel: de week vóór de datum in de bestandsnaam)
   en klik op **Week opslaan**.
4. Sluit het zwarte venster om het programma te stoppen.

## Waar staan de gegevens?

In `gegevens/verbruik.db` in deze map. **Maak hier af en toe een kopie van**
(bijv. naar OneDrive of de netwerkschijf). Wil je het bestand ergens anders
bewaren, zet dan de omgevingsvariabele `GEREEDSCHAPSVERBRUIK_DB` op het
volledige pad.

Werk je later een nieuwe versie van het programma bij, dan blijft
`gegevens/` gewoon staan.
