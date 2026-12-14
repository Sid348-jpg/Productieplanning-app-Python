-- Gereedschapscatalogus (prijslijsten van leveranciers, bijv. Guhring).
-- Eenmalig uitvoeren in Supabase (SQL Editor), VOORDAT de nieuwe versie live gaat.
-- Mag vaker uitgevoerd worden; er gaat niets weg.
--
-- Rechten (afgesproken met de gebruiker): iedere ingelogde gebruiker mag lezen,
-- alleen de beheerder mag importeren/wijzigen/verwijderen.
-- Beheerder = siddiq.klein@degierdrivesystems.com (zelfde als BEHEERDER_EMAIL in de secrets).
create table if not exists public.gereedschap_catalogus (
    id uuid primary key default gen_random_uuid(),
    leverancier text not null,
    code text not null,
    omschrijving text,
    prijs numeric,
    ean text,
    bijgewerkt timestamptz not null default now(),
    unique (leverancier, code)
);
create index if not exists gereedschap_catalogus_ean on public.gereedschap_catalogus (ean);

alter table public.gereedschap_catalogus enable row level security;

drop policy if exists "ingelogden lezen" on public.gereedschap_catalogus;
drop policy if exists "beheerder schrijven" on public.gereedschap_catalogus;

create policy "ingelogden lezen" on public.gereedschap_catalogus
    for select to authenticated using (true);
create policy "beheerder schrijven" on public.gereedschap_catalogus
    for all to authenticated
    using ((auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
    with check ((auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

-- Omschrijving uit de catalogus wordt bij de test bewaard.
alter table public.gereedschap_testen add column if not exists omschrijving text;
