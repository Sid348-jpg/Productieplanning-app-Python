# Overdracht: storingen, hervatten en gereedmeldingen (Python-versie)

Stand 30-11-2026. Alles hieronder staat op GitHub `master` (laatste commit `7f1d63a`) en werkt online.
Werkwijze: stap voor stap, steeds het hele bestand teruggeven (vervangen met Ctrl+A, Ctrl+V),
of Claude past het zelf aan en pusht. Na een wijziging in `utils/` op Streamlit Cloud: Manage app → Reboot app.

## Wat al klaar is

### Stilstand melden — paginas/storingen.py
- Supabase-tabel `storingen`: id, bewerkingsplaats, machine (bij DR0042/DR0043 één machine of "Beide"),
  soort ("Storing" = ongepland, "Onderhoud" = gepland), oorzaak, omschrijving, start_tijd, eind_tijd,
  gemeld_door, status (Open / In behandeling / Opgelost), fotos (bucket `storingsfotos`).
- Vensters: `_nieuwe_melding()` (Melden) en `_bijwerken()` (Bijwerken, Opslaan of Verwijderen).
- **Automatisch stoppen**: `_stop_bij_storing()` / `_stop_lopende_orders()`. Bij melden en bijwerken van
  storing of onderhoud (niet Opgelost, start al begonnen) krijgen open runs in `order_starts` op die machine
  `gestopt_op` = start storing (niet vóór start order). Matchen op `order_starts.machine`
  (leeg → bewerkingsplaats). Daarna `wis_status_cache()`.

### Status en capaciteit — utils/status.py en paginas/planning.py
- Statussen (volgorde): 🟢 In productie, 🟠 Gestopt, 🔴 Storing, 🔧 Onderhoud, 🟣 Gepland, 🔵 Order Gereed.
- Status per bewerking = sleutel (productieordernr, bewerkingsplaats). Laatste start in `order_starts` telt.
- Storing/onderhoud dat nu bezig is (niet Opgelost): lopende en gestopte orders op die machine/plaats
  krijgen 🔴 Storing of 🔧 Onderhoud. Niet gestart: Storing/Onderhoud als de plaats nu stil staat,
  Onderhoud als er onderhoud valt in de eerste geplande week, anders Gepland.
- DR0042/DR0043: één machine stil → geen storingsstatus, wel halve capaciteit eraf.
- `beschikbaar_deel(plaats, week)`: capaciteit na stilstand, per dag binnen werktijd.
- Boven de capaciteitstabel: "🔴 Nu in storing: …" en "🔧 Nu in onderhoud: …" (`stilstand_nu()`).

### Belangrijke tabellen
- `order_starts`: id, productieordernr, artikelnummer, bewerkingsplaats (geplande plaats), machine
  (waar hij echt draait, een bewerkingsplaatscode uit MACHINE_CODES), machinegroep, operator,
  gestart_op, gestopt_op, onbemand, onbemand_uren. Er mag per machine maar één run open staan
  (fout 23505). Starten/stoppen gebeurt in `components/order_actie.py`.
- `afkeur_registraties`: productieordernr, artikelnummer, machinegroep, machine, bewerkingsplaats,
  operator, eerste_controle_door, aantal_goed, afkeur_regels, totaal_afkeur, **gereed** (True = gereedmelding),
  meetrapporten, insteltijd_min, cyclustijd_sec. Wordt geschreven in `components/afkeur_popup.py`.
  Status Order Gereed = er is een regel met gereed = True voor (order, bewerkingsplaats).
- Planning komt uit de import `weekbezetting` (kolommen o.a. productienummer, plaats, artikel, week, uren).

## Nieuwe wensen (deze chat)

### 1. Hervatten na storing/onderhoud
- Als een storing/onderhoud **Opgelost** wordt gezet of **verwijderd**, komt er een vraag voor elke order
  die door die storing automatisch gestopt is: **hervatten?**
- Keuzes per order:
  - **Hervatten op dezelfde machine** → nieuwe run in `order_starts` (start = eindtijd storing of nu).
  - **Al verplaatst naar een andere machine** → kies machine; de order moet dan in de Productieplanning
    **onder die machine** komen te hangen (niet meer onder de oude plaats).
  - **Niet hervatten** → blijft Gestopt.
- Nodig om te onthouden welke runs door welke storing gestopt zijn: bijv. kolom `gestopt_door_storing`
  (id van de storing) in `order_starts` (nieuwe kolom in Supabase), gezet in `_stop_lopende_orders()`.
- Verplaatsen: de planning komt uit de import, dus er is een overschrijving nodig, bijv. tabel
  `order_verplaatsingen` (productieordernr, van_plaats, naar_plaats) die `paginas/planning.py`
  toepast op `planning["plaats"]` en waar `utils/status.py` rekening mee houdt (sleutel order + plaats).
  Let op: er mag op de doelmachine niet al een run open staan.

### 2. Gereed beter zichtbaar in de planning
- Nu alleen een blauw bolletje "🔵 Order Gereed". Gewenst: duidelijk visueel, bijv. hele regel grijs/groen
  met doorgestreept artikelnummer of een ✅-vinkje (AgGrid `getRowStyle` in `paginas/planning.py`,
  `RIJ_STIJL`).

### 3. Gereedmelding verwijderen
- Een gereedmelding moet ongedaan gemaakt kunnen worden; daarna staat de bewerking weer als
  🟣 Gepland (of Gestopt als er al runs zijn — te bespreken) in de planning.
- Waar: venster bij klik op een gereed gemelde regel in de planning, en/of op de Afkeur-pagina.
- Kiezen: regel met gereed = True verwijderen of alleen `gereed` op False zetten (afkeurgegevens bewaren).
  Daarna `wis_status_cache()`.

## Nog open (later)
- **Benutting**: gepland onderhoud van de capaciteit afhalen (paginas/benutting.py, utils/benutting.py).
  Open vraag: storing ook van de capaciteit af, of als verlies zichtbaar laten? Advies: alleen onderhoud.
