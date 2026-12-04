-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: de tabel en de gegevens blijven staan, alleen de
-- toegangsregels (policies) worden weggehaald en opnieuw gezet.
-- Tabel voor de gegevens van de finance-app: machine-uurtarieven, personeel en het voorraadrapport.
--
-- Toegang (lezen en opslaan), afgesproken met de gebruiker:
--   siddiq.klein@degierdrivesystems.com
--   wouter.heezen@degierdrivesystems.com
-- Dezelfde adressen moeten in de app toegang hebben: BEHEERDER_EMAIL en FINANCE_EMAILS in de secrets.

create table if not exists finance_gegevens (
  naam text primary key,
  data jsonb not null,
  bijgewerkt timestamptz not null default now()
);

alter table finance_gegevens enable row level security;

-- Oude toegangsregels weghalen (ook die uit de eerste versie van dit bestand).
drop policy if exists "finance lezen" on finance_gegevens;
drop policy if exists "finance schrijven" on finance_gegevens;
drop policy if exists "finance alleen beheerder lezen" on finance_gegevens;
drop policy if exists "finance alleen beheerder schrijven" on finance_gegevens;

-- Financiële gegevens: alleen deze e-mailadressen mogen lezen en schrijven.
create policy "finance lezen" on finance_gegevens
  for select to authenticated
  using (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com',
    'wouter.heezen@degierdrivesystems.com'
  ));

create policy "finance schrijven" on finance_gegevens
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com',
    'wouter.heezen@degierdrivesystems.com'
  ))
  with check (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com',
    'wouter.heezen@degierdrivesystems.com'
  ));

-- Controle: welke toegangsregels staan er nu op de tabel?
-- select policyname, cmd, qual from pg_policies where tablename = 'finance_gegevens';
