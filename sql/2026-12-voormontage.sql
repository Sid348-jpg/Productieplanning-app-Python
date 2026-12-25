-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Voormontage: eigen voorraad van de assemblage (niet in Bemet), per artikelnummer.
--
-- Toegang: iedereen die ingelogd is mag lezen; boeken en artikelen beheren mag alleen de beheerder
-- en wie "Mag assemblage afvinken" heeft (tabblad Gebruikers, bijv. Maeve).
--   Beheerder: siddiq.klein@degierdrivesystems.com (dezelfde als BEHEERDER_EMAIL in de secrets)
-- Boekingen kunnen niet gewijzigd of verwijderd worden; corrigeren gaat met een telling.

alter table gebruikers_toegang add column if not exists mag_assemblage boolean not null default false;

create table if not exists voormontage_producten (
  artikelnummer text primary key,
  omschrijving text not null default '',
  minimum integer not null default 0 check (minimum >= 0),
  melding boolean not null default false,
  actief boolean not null default true
);

create table if not exists voormontage_mutaties (
  id bigint generated always as identity primary key,
  artikelnummer text not null references voormontage_producten (artikelnummer),
  aantal integer not null,
  soort text not null check (soort in ('gebouwd', 'gebruikt', 'telling')),
  productiedatum date,
  door text,
  op timestamptz not null default now()
);

create index if not exists voormontage_mutaties_artikel on voormontage_mutaties (artikelnummer);

create or replace view voormontage_voorraad with (security_invoker = true) as
  select p.artikelnummer, p.omschrijving, p.minimum, p.melding, p.actief,
         coalesce(sum(m.aantal), 0)::integer as voorraad,
         max(m.productiedatum) as laatste_productiedatum
  from voormontage_producten p
  left join voormontage_mutaties m on m.artikelnummer = p.artikelnummer
  group by p.artikelnummer;

grant select on voormontage_voorraad to authenticated;

alter table voormontage_producten enable row level security;
alter table voormontage_mutaties enable row level security;

drop policy if exists "voormontage producten lezen" on voormontage_producten;
drop policy if exists "voormontage producten toevoegen" on voormontage_producten;
drop policy if exists "voormontage producten wijzigen" on voormontage_producten;
drop policy if exists "voormontage mutaties lezen" on voormontage_mutaties;
drop policy if exists "voormontage mutaties boeken" on voormontage_mutaties;

create policy "voormontage producten lezen" on voormontage_producten
  for select to authenticated using (true);

create policy "voormontage producten toevoegen" on voormontage_producten
  for insert to authenticated
  with check (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_assemblage)
  );

create policy "voormontage producten wijzigen" on voormontage_producten
  for update to authenticated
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

create policy "voormontage mutaties lezen" on voormontage_mutaties
  for select to authenticated using (true);

create policy "voormontage mutaties boeken" on voormontage_mutaties
  for insert to authenticated
  with check (
    lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
    or exists (select 1 from gebruikers_toegang g
               where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_assemblage)
  );
