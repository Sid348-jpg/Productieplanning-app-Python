-- Gereedschap testen: iedere ingelogde gebruiker mag tests wijzigen en
-- verwijderen (keuze van de gebruiker, december 2026).
-- Eenmalig uitvoeren in Supabase (SQL Editor), VOORDAT de nieuwe versie live gaat.
--
-- Was: alleen de beheerder mocht tests wijzigen/verwijderen.
-- Leveranciers en parameters blijven alleen voor de beheerder.

-- 1. Tests wijzigen en verwijderen: iedere ingelogde gebruiker
drop policy if exists "beheerder wijzigen" on public.gereedschap_testen;
drop policy if exists "beheerder verwijderen" on public.gereedschap_testen;
drop policy if exists "ingelogden wijzigen" on public.gereedschap_testen;
drop policy if exists "ingelogden verwijderen" on public.gereedschap_testen;

create policy "ingelogden wijzigen" on public.gereedschap_testen
    for update to authenticated using (true) with check (true);
create policy "ingelogden verwijderen" on public.gereedschap_testen
    for delete to authenticated using (true);

-- 2. Foto's van een verwijderde test mogen ook weg (alleen map fotos/;
--    logo's blijven alleen voor de beheerder)
drop policy if exists "ingelogden verwijderen fotos gereedschap" on storage.objects;
create policy "ingelogden verwijderen fotos gereedschap" on storage.objects
    for delete to authenticated
    using (bucket_id = 'gereedschap' and name like 'fotos/%');
