# Wensenlijst

Dingen die we later nog willen doen. Bovenaan = belangrijkst.

## Open

- [ ] **Lege import tegenhouden op de Beheer-pagina**
  Als een Bemet-bestand (WB_WEEKBEZ, OI_INPRO, LM_MAT) 0 regels heeft,
  gooit de knop Importeren nu de oude lijst weg en zet er een lege lijst
  voor in de plaats. Oplossing: bij 0 regels een rode melding tonen en
  geen knop Importeren. (auto_import.py doet dit al goed.)
- [ ] Skill "Order starten en stoppen" bijwerken: twee orders tegelijk op
  één machine mag (gemixt produceren, bijv. huis en deksel).
- [ ] Geproduceerde uren (AO_TIJDR) in een eigen tabel zetten in plaats van
  één groot blok in "gegevens" (wordt anders steeds trager).
- [ ] Storingen verwijderen alleen voor de beheerder.
- [ ] SQL van de Supabase-tabellen en beveiligingsregels (RLS) in de repo
  bewaren.
- [ ] Apart Supabase-account voor auto_import.py (in plaats van het
  beheerderswachtwoord).
- [ ] Planning: huidige week bepalen met Nederlandse tijd (nu servertijd).
- [ ] Dubbele code samenvoegen (DR0041/FR001-omzetting, orderhistorie
  opslaan, ophalen per 1000 regels).
- [ ] Automatische tests voor PCE en het inlezen van Bemet-bestanden.

## Klaar

- [x] Afgeronde orders grijs en doorgestreept in de planning; hun uren
  tellen niet meer mee in de capaciteit

- [x] Beheerder kan boekingen wijzigen en verwijderen (Productieplanning)
- [x] Vaste versienummers in requirements.txt
