-- Afkeurhistorie: de oude afkeurlijsten (Excel) van vóór/naast de app.
-- Eenmalig uitvoeren in Supabase: SQL Editor -> New query -> plakken -> Run.
-- Veilig om vaker uit te voeren ("if not exists"); bestaande gegevens blijven staan,
-- alleen de toegangsregels (policies) worden weggehaald en opnieuw gezet.
--
-- Toegang (lezen en opslaan), afgesproken met de gebruiker:
--   siddiq.klein@degierdrivesystems.com
-- Hetzelfde adres moet in de app de beheerder zijn: BEHEERDER_EMAIL in de secrets.
--
-- Aparte tabel, zodat de oude lijsten niet gemengd raken met de
-- gereedmeldingen uit de app (tabel afkeur_registraties).

create table if not exists public.afkeur_historie (
    id                  bigint generated always as identity primary key,
    lijst               text not null,          -- Sprints/CTX, EMAG, Hecs of Vertanding
    bronbestand         text,                   -- naam van het Excelbestand
    bron_regel          integer,                -- regelnummer in de Excel
    artikelnummer       text not null,
    omschrijving        text,
    datum               date,                   -- leeg als de Excel geen datum had
    machinegroep        text,                   -- bijv. Draaien, Frezen
    bewerkingsplaats    text,                   -- bijv. DR0042; leeg als de machine onbekend is
    machine             text,                   -- bijv. Sprint 65-2 of DR004
    machine_in_excel    text,                   -- machine zoals in de Excel getypt
    aantal_geproduceerd integer not null default 0,  -- inclusief afkeur
    aantal_goed         integer not null default 0,  -- geproduceerd min afkeur
    totaal_afkeur       integer not null default 0,
    afkeur_regels       jsonb not null default '[]'::jsonb,  -- [{"oorzaak": ..., "aantal": ...}]
    ingevoerd_door      text,
    probleem            text,
    correcties          text,                   -- wat de import heeft verbeterd
    geimporteerd_op     timestamptz not null default now()
);

create index if not exists afkeur_historie_lijst_idx on public.afkeur_historie (lijst);
create index if not exists afkeur_historie_datum_idx on public.afkeur_historie (datum);

alter table public.afkeur_historie enable row level security;

drop policy if exists "afkeur historie lezen" on public.afkeur_historie;
drop policy if exists "afkeur historie schrijven" on public.afkeur_historie;

-- Alleen dit e-mailadres mag lezen en schrijven.
create policy "afkeur historie lezen" on public.afkeur_historie
  for select to authenticated
  using (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com'
  ));

create policy "afkeur historie schrijven" on public.afkeur_historie
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com'
  ))
  with check (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com'
  ));

-- Controle: deze query moet 2 regels tonen (lezen en schrijven)
select policyname, cmd from pg_policies where tablename = 'afkeur_historie';
