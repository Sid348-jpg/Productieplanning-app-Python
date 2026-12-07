-- Frezen: de codes van de freesmachines gelijk aan Bemet zetten.
--
-- Nieuw (zoals in Bemet):
--   FR001 = H50-1, FR002 = H50-2, FR003 = H50-3,
--   FR004 = HEC500D 2, FR005 = HEC500D 1
-- Oud (alleen in de app):
--   FR006 = H50-1, FR007 = H50-2, FR008 = H50-3, FR003 = HEC500D 1
--
-- 1. In alle tabellen worden FR006/FR007/FR008 omgezet naar FR001/FR002/FR003.
--    Die oude codes komen niet uit Bemet, dus dit is altijd juist.
-- 2. Alleen in de tabellen waar de machine uit de lijst van de app werd
--    gekozen (storingen, onderhoud_controles, gereedschap_testen,
--    afkeur_historie) betekende FR003 "HEC500D 1"; daar wordt FR003 eerst FR005.
--    In de tabellen met codes uit Bemet (order_starts, afkeur_registraties)
--    was FR003 al H50-3 en blijft het staan.
--
-- Er wordt niets verwijderd. Het bestand kan vaker gedraaid worden: de
-- omzetting gebeurt maar één keer (vastgelegd in de tabel app_migraties).

create table if not exists app_migraties (
    naam text primary key,
    uitgevoerd_op timestamptz not null default now()
);
alter table app_migraties enable row level security;  -- geen toegang via de app

do $$
begin
    if exists (select 1 from app_migraties where naam = 'frezen-codes-bemet') then
        raise notice 'Al eerder omgezet, niets gedaan.';
        return;
    end if;

    -- Stap 2: FR003 (HEC500D 1 in de app) -> FR005, alleen in de keuzelijst-tabellen
    update storingen           set bewerkingsplaats = 'FR005' where bewerkingsplaats = 'FR003';
    update storingen           set machine          = 'FR005' where machine          = 'FR003';
    update onderhoud_controles set bewerkingsplaats = 'FR005' where bewerkingsplaats = 'FR003';
    update gereedschap_testen  set bewerkingsplaats = 'FR005' where bewerkingsplaats = 'FR003';
    update afkeur_historie     set bewerkingsplaats = 'FR005' where bewerkingsplaats = 'FR003';

    -- Stap 1: FR006/FR007/FR008 -> FR001/FR002/FR003, in alle tabellen
    update storingen           set bewerkingsplaats = 'FR00' || (substr(bewerkingsplaats, 5, 1)::int - 5) where bewerkingsplaats in ('FR006', 'FR007', 'FR008');
    update storingen           set machine          = 'FR00' || (substr(machine, 5, 1)::int - 5)          where machine          in ('FR006', 'FR007', 'FR008');
    update onderhoud_controles set bewerkingsplaats = 'FR00' || (substr(bewerkingsplaats, 5, 1)::int - 5) where bewerkingsplaats in ('FR006', 'FR007', 'FR008');
    update gereedschap_testen  set bewerkingsplaats = 'FR00' || (substr(bewerkingsplaats, 5, 1)::int - 5) where bewerkingsplaats in ('FR006', 'FR007', 'FR008');
    update afkeur_historie     set bewerkingsplaats = 'FR00' || (substr(bewerkingsplaats, 5, 1)::int - 5) where bewerkingsplaats in ('FR006', 'FR007', 'FR008');
    update order_starts        set bewerkingsplaats = 'FR00' || (substr(bewerkingsplaats, 5, 1)::int - 5) where bewerkingsplaats in ('FR006', 'FR007', 'FR008');
    update order_starts        set machine          = 'FR00' || (substr(machine, 5, 1)::int - 5)          where machine          in ('FR006', 'FR007', 'FR008');
    update afkeur_registraties set bewerkingsplaats = 'FR00' || (substr(bewerkingsplaats, 5, 1)::int - 5) where bewerkingsplaats in ('FR006', 'FR007', 'FR008');
    update afkeur_registraties set machine          = 'FR00' || (substr(machine, 5, 1)::int - 5)          where machine          in ('FR006', 'FR007', 'FR008');

    insert into app_migraties (naam) values ('frezen-codes-bemet');
end $$;
