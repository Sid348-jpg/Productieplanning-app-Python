# Ontwerp: pagina "Levertijd berekenen"

Goedgekeurd ontwerp: `levertijd_voorstel.png` (alle gegevens verzonnen).
`voorbeeld_berekening.py` en `maak_voorbeeld.py` maken alleen het plaatje
(`voorbeeld.html`); het is geen code voor de app.

## Doel
De planner uploadt zelf de Bemet-export met te produceren orders. De app stelt
per order een haalbare leverdatum voor, met de datum om materiaal te bestellen
en de eerste machine te starten. Downloaden als Excel; in Bemet verandert niets.

## Afgesproken met de gebruiker
1. Export: OI_INPRO_TEPRO.txt (ontvangen 28-12-2026); machines en uren per
   artikel staan er niet in.
2. Machines mogen tot 100% van de WeekCapa gepland worden.
3. Maximale WIP: begin met 55 orders voor de hele hal (gekozen 27-12-2026), aan te
   passen op de pagina. Vertanden heeft een eigen maximum: 25.
4. Voorrang: orders die nog een 2e bewerking hebben of nog naar uitbesteding
   (UB) gaan, gaan altijd voor.
5. Geen vaste tijden: tijden (invoer, materiaal, wachten tussen machines, einde)
   uit de Bemet-exports halen, dezelfde bronnen als de PCE-berekening.
6. Harden en verzinken: doorlooptijd ook uit de Bemet-exports (uitbesteding).
7. Toegang: eerst alleen de beheerder; daarna via het toewijzen van pagina's
   in Beheer (pagina Gebruikers).

## Rekenidee
- Alleen vrije uren gebruiken: capaciteit min geplande uren, storing, onderhoud
  en vrije dagen.
- De drukste machine bepaalt de datum; stappen ervoor zo laat mogelijk starten,
  zodat er weinig ligt te wachten.
- Boven de maximale WIP start een nieuwe order eerst eerder (op tijd blijven);
  is daar geen plek, dan later.
- Kan het eerder dan gewenst: later starten, passend op de gewenste datum.

## Nog open
- Volgorde binnen de voorrangsgroep (in het plaatje: vroegste gewenste datum).
- Wat te doen als een tijd niet in de gegevens staat (bijv. nieuw artikel).
