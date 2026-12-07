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
   Je kunt ook meerdere exports tegelijk kiezen (Ctrl ingedrukt houden of
   alles selecteren met Ctrl+A), bijvoorbeeld alle oude weken in één keer.
3. Controleer in de tabel per bestand de week (voorstel: de week vóór de
   datum in de bestandsnaam) en klik op **Opslaan**. Weken die er al in
   staan worden overgeslagen, tenzij je kiest om ze te vervangen.
4. Sluit het zwarte venster om het programma te stoppen.

## Op je telefoon

De laptop draait het programma; je telefoon opent het via de wifi.

1. Start het programma op de laptop en ga naar het tabblad **Telefoon**.
2. Stel een wachtwoord in (minstens 6 tekens).
3. Scan de QR-code met de camera van je telefoon (of typ de link over) en
   log in met het wachtwoord.
4. Handig: zet de pagina op je beginscherm (Safari: Delen → Zet op
   beginscherm).

Let op:
- De laptop moet aan staan (niet in slaapstand), het programma moet
  draaien en de telefoon moet op **hetzelfde netwerk** zitten. Van buiten
  het bedrijf (4G/5G): zie Tailscale hieronder.
- Windows vraagt bij de eerste start of Python het netwerk mag gebruiken:
  kies **Toestaan** (privénetwerken). Op een gastnetwerk kunnen apparaten
  elkaar vaak niet zien.
- Het IP-adres van de laptop kan veranderen; kijk dan opnieuw in het
  tabblad Telefoon.

## Van buiten het bedrijf (Tailscale)

Met Tailscale (gratis voor eigen gebruik) maken je laptop en telefoon een
eigen, versleutelde verbinding. Zo open je het programma ook thuis of via
4G/5G, zonder dat er iets online komt of open hoeft in het bedrijfsnetwerk.

**Vraag eerst IT** of je Tailscale op de werklaptop mag installeren.

Eenmalig:
1. Laptop: installeer Tailscale via https://tailscale.com/download en log
   in (bijv. met je Microsoft- of Google-account).
2. Telefoon: installeer de app **Tailscale** (App Store / Play Store) en log
   in met **hetzelfde account**. Zet de schakelaar aan.
3. Laptop: start het programma, tabblad **Telefoon**, kopje **3. Van buiten
   het bedrijf**. Scan de QR-code met je telefoon en log in met het
   wachtwoord.

Daarna: Tailscale aan op de telefoon → link openen. Het wachtwoord blijft
nodig. De laptop moet nog steeds aan staan, het programma moet draaien en
de laptop moet internet hebben. Zet de slaapstand van de laptop eventueel
uit als hij aan de lader zit (Instellingen → Systeem → Energie).

## Waar staan de gegevens?

In `gegevens/verbruik.db` in deze map. **Maak hier af en toe een kopie van**
(bijv. naar OneDrive of de netwerkschijf). Wil je het bestand ergens anders
bewaren, zet dan de omgevingsvariabele `GEREEDSCHAPSVERBRUIK_DB` op het
volledige pad.

Werk je later een nieuwe versie van het programma bij, dan blijft
`gegevens/` gewoon staan.
