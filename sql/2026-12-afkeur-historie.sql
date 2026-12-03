-- Afkeurhistorie: de oude afkeurlijsten (Excel) van vóór/naast de app.
-- Eenmalig uitvoeren in Supabase: SQL Editor -> New query -> plakken -> Run.
-- Veilig om vaker uit te voeren ("if not exists"); bestaande gegevens blijven staan.
--
-- Aparte tabel, zodat de oude lijsten niet gemengd raken met de
-- gereedmeldingen uit de app (tabel afkeur_registraties).
--
-- LET OP: de toegangsregels (Row Level Security) staan hier nog niet in.
-- Die worden toegevoegd zodra is afgesproken wie mag lezen en opslaan.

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

-- Controle: deze query moet 1 regel tonen
select table_name from information_schema.tables where table_name = 'afkeur_historie';
