-- Gereedschap testen: materiaal en seriegrootte bij Algemeen.
-- Eenmalig uitvoeren in Supabase (SQL Editor), VOORDAT de nieuwe versie live gaat.
-- De kolommen ruwheid_ra en kwaliteit blijven bestaan (oude gegevens blijven bewaard),
-- maar worden in de app niet meer ingevuld of getoond.
alter table public.gereedschap_testen
    add column if not exists materiaal text,
    add column if not exists seriegrootte integer;
