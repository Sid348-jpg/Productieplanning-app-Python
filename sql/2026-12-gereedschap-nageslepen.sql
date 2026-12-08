-- Gereedschapskosten: nieuwprijs en prijs na naslijpen.
-- Uitvoeren in Supabase -> SQL Editor, VOORDAT de nieuwe versie (test of live) gebruikt wordt;
-- anders mislukt het opslaan van prijzen. Mag vaker uitgevoerd worden; verwijdert niets.
--
-- Toegang verandert niet: dezelfde tabellen met dezelfde toegangsregels als in
-- sql/2026-12-gereedschap-kosten.sql (prijzen lezen: de afgesproken adressen daar;
-- prijzen aanpassen: alleen siddiq.klein@degierdrivesystems.com).
--
--   gereedschap_prijzen.prijs_nageslepen : prijs per stuk van een nageslepen gereedschap
--   gereedschap_prijzen.prijs            : mag nu leeg zijn (alleen een naslijpprijs bekend)
--   gereedschap_boekingen.nageslepen     : true = nageslepen gereedschap geboekt
alter table gereedschap_prijzen add column if not exists prijs_nageslepen numeric
    check (prijs_nageslepen >= 0);
alter table gereedschap_prijzen alter column prijs drop not null;
alter table gereedschap_boekingen add column if not exists nageslepen boolean not null default false;
