-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Per e-mailadres: welke pagina's (bestandsnamen uit utils/menu.py) die gebruiker ziet.
--
-- Toegang: de beheerder mag alles lezen en schrijven; elke gebruiker mag alleen de eigen regel lezen.
--   Beheerder: siddiq.klein@degierdrivesystems.com (dezelfde als BEHEERDER_EMAIL in de secrets)

create table if not exists gebruikers_toegang (
  email text primary key,
  paginas jsonb not null default '[]'::jsonb,
  bijgewerkt timestamptz not null default now()
);

alter table gebruikers_toegang enable row level security;

drop policy if exists "toegang eigen regel lezen" on gebruikers_toegang;
drop policy if exists "toegang beheerder alles" on gebruikers_toegang;

create policy "toegang eigen regel lezen" on gebruikers_toegang
  for select to authenticated
  using (lower(email) = lower(auth.jwt() ->> 'email'));

create policy "toegang beheerder alles" on gebruikers_toegang
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
  with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');
