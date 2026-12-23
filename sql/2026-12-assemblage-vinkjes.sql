-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Vinkjes op de assemblageplanning (gaan bouwen, afbouwen, spuiten, klaar).
--
-- Toegang: iedereen die ingelogd is mag lezen; aanvinken mag alleen de beheerder en wie
-- "Mag assemblage afvinken" heeft (tabblad Gebruikers).
--   Beheerder: siddiq.klein@degierdrivesystems.com (dezelfde als BEHEERDER_EMAIL in de secrets)

alter table gebruikers_toegang add column if not exists mag_assemblage boolean not null default false;

create table if not exists assemblage_status (
  productienummer text not null,
  artikelnummer text not null,
  status text not null check (status in ('bouwen', 'afbouwen', 'spuiten', 'klaar')),
  door text,
  bijgewerkt timestamptz not null default now(),
  primary key (productienummer, artikelnummer)
);

alter table assemblage_status enable row level security;

drop policy if exists "assemblage status lezen" on assemblage_status;
drop policy if exists "assemblage status afvinken" on assemblage_status;

create policy "assemblage status lezen" on assemblage_status
  for select to authenticated
  using (true);

create policy "assemblage status afvinken" on assemblage_status
  for all to authenticated
  using (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_assemblage)
  )
  with check (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_assemblage)
  );
