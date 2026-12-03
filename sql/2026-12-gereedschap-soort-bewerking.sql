-- Gereedschap testen: soort bewerking (bijv. Voordraaien, Insteken, Boren)
-- en de velden voor draadsnijden/tappen/draadfrezen.
-- Eenmalig uitvoeren in Supabase (SQL Editor), VOORDAT de nieuwe versie live gaat,
-- anders mislukt het opslaan van een test.
alter table public.gereedschap_testen
    add column if not exists soort_bewerking text,
    add column if not exists spoed numeric,
    add column if not exists aantal_snedes integer;
