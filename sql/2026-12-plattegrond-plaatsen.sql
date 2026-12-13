-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren, alleen de toegangsregels
-- (policies) worden weggehaald en opnieuw gezet.
-- Eerst sql/2026-12-verspaning-bundels.sql (moet al gedaan zijn), dan dit bestand.
--
-- Dashboard (plattegrond verspaning): bakken en pallets plaatsen en weghalen, en het
-- recht "Mag materiaal plaatsen" per gebruiker (Beheer > Gebruikers).
--
-- Toegang, afgesproken met de gebruiker:
--   lezen: iedereen die ingelogd is
--   plaatsen / weghalen (bundels, bakken, pallets):
--     siddiq.klein@degierdrivesystems.com (altijd)
--     en iedereen met het vinkje mag_plaatsen in gebruikers_toegang
--   (elke gebruiker mag de eigen regel in gebruikers_toegang lezen; daarom werkt de controle hieronder)

-- 1. Recht per gebruiker: nieuwe en bestaande gebruikers standaard "nee"
alter table gebruikers_toegang add column if not exists mag_plaatsen boolean not null default false;

-- 2. Bakken en pallets op een plek: artikel, PO-nummer en hoeveel bakken/pallets.
--    Per plek kunnen meerdere regels staan (net als bij de bundels).
create table if not exists verspaning_dragers (
  id bigint generated always as identity primary key,
  locatie text not null,
  soort text not null check (soort in ('bak', 'pallet')),
  artikelnummer text not null,
  po_nummer text not null default '',
  aantal integer not null check (aantal > 0),   -- aantal bakken of pallets
  geplaatst_door text,
  bijgewerkt timestamptz not null default now()
);
create index if not exists verspaning_dragers_locatie on verspaning_dragers (locatie);

alter table verspaning_dragers enable row level security;

drop policy if exists "dragers lezen" on verspaning_dragers;
drop policy if exists "dragers schrijven" on verspaning_dragers;

create policy "dragers lezen" on verspaning_dragers
  for select to authenticated
  using (true);

create policy "dragers schrijven" on verspaning_dragers
  for all to authenticated
  using (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_plaatsen)
  )
  with check (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_plaatsen)
  );

-- 3. Bundels: voortaan ook voor iedereen met het vinkje (eerst alleen de beheerder)
drop policy if exists "bundels schrijven" on verspaning_bundels;

create policy "bundels schrijven" on verspaning_bundels
  for all to authenticated
  using (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_plaatsen)
  )
  with check (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_plaatsen)
  );

-- Controle:
-- select policyname, cmd from pg_policies where tablename in ('verspaning_dragers', 'verspaning_bundels');
-- select email, mag_plaatsen from gebruikers_toegang order by email;
