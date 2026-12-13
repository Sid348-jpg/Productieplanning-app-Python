-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: tabellen en gegevens blijven staan, alleen de
-- toegangsregels (policies) worden weggehaald en opnieuw gezet.
--
-- Plattegrond verspaning: vak "Ruw gietwerk" (pallets, een aantal naast elkaar en 3 hoog).
--
-- Toegang, afgesproken met de gebruiker:
--   lezen: iedereen die ingelogd is
--   pallets invullen / weghalen en het aantal naast elkaar aanpassen:
--     siddiq.klein@degierdrivesystems.com (beheerder, altijd)
--     en gebruikers met het vinkje "Mag ruw gietwerk invullen" (gebruikers_toegang.mag_gietwerk)

-- Vinkje per gebruiker (standaard uit)
alter table gebruikers_toegang add column if not exists mag_gietwerk boolean not null default false;

-- Per plek (RG-kolom-rij) één pallet met één artikelnummer (begint met E.R)
create table if not exists ruw_gietwerk_pallets (
  plek text primary key check (plek ~ '^RG-[0-9]{2}-[1-3]$'),
  artikelnummer text not null check (upper(artikelnummer) like 'E.R%'),
  geplaatst_door text,
  bijgewerkt timestamptz not null default now()
);

-- Eén rij: aantal pallets naast elkaar
create table if not exists ruw_gietwerk_instelling (
  id int primary key default 1 check (id = 1),
  breed int not null default 6 check (breed between 1 and 12),
  bijgewerkt timestamptz not null default now()
);
insert into ruw_gietwerk_instelling (id, breed) values (1, 6) on conflict (id) do nothing;

alter table ruw_gietwerk_pallets enable row level security;
alter table ruw_gietwerk_instelling enable row level security;

drop policy if exists "gietwerk lezen" on ruw_gietwerk_pallets;
drop policy if exists "gietwerk schrijven" on ruw_gietwerk_pallets;
drop policy if exists "gietwerk instelling lezen" on ruw_gietwerk_instelling;
drop policy if exists "gietwerk instelling schrijven" on ruw_gietwerk_instelling;

create policy "gietwerk lezen" on ruw_gietwerk_pallets
  for select to authenticated
  using (true);

create policy "gietwerk schrijven" on ruw_gietwerk_pallets
  for all to authenticated
  using (
    lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com')
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_gietwerk)
  )
  with check (
    lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com')
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_gietwerk)
  );

create policy "gietwerk instelling lezen" on ruw_gietwerk_instelling
  for select to authenticated
  using (true);

create policy "gietwerk instelling schrijven" on ruw_gietwerk_instelling
  for all to authenticated
  using (
    lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com')
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_gietwerk)
  )
  with check (
    lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com')
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_gietwerk)
  );

-- Controle:
-- select policyname, cmd, qual from pg_policies where tablename like 'ruw_gietwerk%';
-- select * from ruw_gietwerk_pallets order by plek;
-- select email, mag_gietwerk from gebruikers_toegang order by email;
