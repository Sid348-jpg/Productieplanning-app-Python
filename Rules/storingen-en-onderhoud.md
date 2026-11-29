NAAM:          Regels - Storingen en onderhoud
HOORT BIJ:     Skills/storingen-en-onderhoud.md

REGELS:
- Soort heet in de database "Storing" of "Onderhoud"; in de app
  "Ongeplande stilstand" (rood) en "Geplande stilstand" (blauw).
- Status: Open, In behandeling, Opgelost. Bij Opgelost is een
  eindtijd verplicht; de eindtijd moet na de starttijd liggen.
- Tijden in stappen van 5 minuten, Nederlandse tijd.
- Geen eindtijd = de machine staat stil tot het eind van de huidige
  week (voor status en capaciteit; verder is onbekend).
- Melding voor één machine van DR0042/DR0043: alleen die machine
  staat stil, de plaats als geheel niet. "Beide" = hele plaats.
- Lopende orders automatisch stoppen bij melden/bijwerken, alleen als
  de melding niet Opgelost is en al begonnen is:
  - stoptijd = starttijd van de melding, maar niet vóór de start van
    de order
  - orders die gestart zijn nadat de machine weer draaide blijven lopen
  - gematcht op de machine waarop de order draait
- Status van orders (zie Rules/productieplanning-met-capaciteit.md):
  - storing/onderhoud telt alleen als de melding niet Opgelost is en
    nu loopt
  - afgerond onderhoud (Opgelost of voorbij) geeft geen 🔧 meer bij
    geplande orders
- Capaciteit: alle stilstand (ook afgerond) gaat af van de WeekCapa,
  binnen de werktijd (ma-do 06:00-22:45, vr 06:00-22:00); bij
  DR0042/DR0043 telt elke machine voor de helft.
- Stilstand in dagen = eindtijd - starttijd (open melding: tot nu);
  in de tegels alleen het deel binnen de gekozen periode.
- Alleen e-mailadressen in STORING_MELDERS (secrets.toml) zien de
  knoppen; staat die lijst er niet, dan ziet iedereen ze en bewaakt
  Supabase wie mag opslaan.
- Bij verwijderen gaan ook de foto's/bestanden uit de opslag.
