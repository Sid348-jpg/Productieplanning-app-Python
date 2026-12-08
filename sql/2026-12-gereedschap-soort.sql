-- Uitvoeren in Supabase -> SQL Editor (eerst op Productieplanning-TEST).
-- Mag vaker uitgevoerd worden; er gaat niets weg.
--
-- Soort gereedschap per gereedschap (dezelfde lijst als "Type gereedschap" bij
-- Gereedschap testen: Wisselplaat, VHM frees, VHM boor, ...). Toegang blijft zoals het was:
-- iedereen mag nieuw gereedschap toevoegen, alleen de beheerder past het aan.
alter table gereedschap_artikelen add column if not exists soort text;
