-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren, alleen de toegangsregels
-- (policies) worden weggehaald en opnieuw gezet.
-- Eerst sql/2026-12-plattegrond-plaatsen.sql (kolom mag_plaatsen), dan dit bestand.
--
-- Dashboard (plattegrond verspaning): vak "Ruw gietwerk". De pallets zelf staan in
-- verspaning_dragers (zoals alle palletplekken, plekcode RG-kolom-rij); hier alleen
-- hoeveel pallets er naast elkaar staan.
--
-- Toegang, afgesproken met de gebruiker:
--   lezen: iedereen die ingelogd is
--   aantal naast elkaar aanpassen:
--     siddiq.klein@degierdrivesystems.com (beheerder, altijd)
--     en gebruikers met het vinkje "Mag materiaal plaatsen" (gebruikers_toegang.mag_plaatsen)

-- Eén rij: aantal pallets naast elkaar
create table if not exists ruw_gietwerk_instelling (
  id int primary key default 1 check (id = 1),
  breed int not null default 6 check (breed between 1 and 12),
  bijgewerkt timestamptz not null default now()
);
insert into ruw_gietwerk_instelling (id, breed) values (1, 6) on conflict (id) do nothing;

alter table ruw_gietwerk_instelling enable row level security;

drop policy if exists "gietwerk instelling lezen" on ruw_gietwerk_instelling;
drop policy if exists "gietwerk instelling schrijven" on ruw_gietwerk_instelling;

create policy "gietwerk instelling lezen" on ruw_gietwerk_instelling
  for select to authenticated
  using (true);

create policy "gietwerk instelling schrijven" on ruw_gietwerk_instelling
  for all to authenticated
  using (
    lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com')
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_plaatsen)
  )
  with check (
    lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com')
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_plaatsen)
  );

-- Controle:
-- select policyname, cmd, qual from pg_policies where tablename = 'ruw_gietwerk_instelling';
-- select * from ruw_gietwerk_instelling;
