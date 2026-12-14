-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren en er wordt niets gewist.
-- Eerst sql/2026-12-verspaning-bundels.sql en sql/2026-12-plattegrond-plaatsen.sql (moeten al gedaan zijn).
--
-- Dashboard (plattegrond verspaning): bijhouden hoe lang een order waar stond (wachttijd voor de PCE).
-- - Weghalen wist de regel niet meer, maar zet weggehaald_op (en wie). De app toont alleen regels
--   zonder weggehaald_op; de oude regels blijven bewaard als historie.
-- - Zodra een order op een machine start (nieuwe regel in order_starts zonder stoptijd), haalt de
--   database die order automatisch weg uit de stelling en van de bak-/palletplekken.
--
-- Toegang: verandert NIET. Zoals afgesproken met de gebruiker:
--   lezen: iedereen die ingelogd is
--   plaatsen / weghalen (bundels, bakken, pallets):
--     siddiq.klein@degierdrivesystems.com (altijd)
--     en iedereen met het vinkje mag_plaatsen in gebruikers_toegang
--   (de bestaande policies "bundels schrijven" en "dragers schrijven" gelden ook voor weghalen
--   met weggehaald_op). Het automatisch weghalen bij starten doet de database zelf (trigger),
--   daarvoor hoeft de operator het vinkje niet te hebben.

-- 1. Kolommen voor de historie
alter table verspaning_bundels add column if not exists weggehaald_op timestamptz;
alter table verspaning_bundels add column if not exists weggehaald_door text;
alter table verspaning_dragers add column if not exists weggehaald_op timestamptz;
alter table verspaning_dragers add column if not exists weggehaald_door text;

create index if not exists verspaning_bundels_open on verspaning_bundels (locatie) where weggehaald_op is null;
create index if not exists verspaning_dragers_open on verspaning_dragers (locatie) where weggehaald_op is null;
create index if not exists verspaning_bundels_po on verspaning_bundels (po_nummer) where weggehaald_op is null;
create index if not exists verspaning_dragers_po on verspaning_dragers (po_nummer) where weggehaald_op is null;

-- 2. Order gestart -> van zijn plek(ken) af. De starttijd is het einde van het wachten
--    (nooit vóór het moment van plaatsen).
create or replace function verspaning_order_gestart()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  if new.gestopt_op is null and coalesce(trim(new.productieordernr), '') <> '' then
    update verspaning_bundels
       set weggehaald_op = greatest(coalesce(new.gestart_op, now()), bijgewerkt),
           weggehaald_door = 'automatisch: gestart op ' || coalesce(new.machine, new.bewerkingsplaats, '')
     where weggehaald_op is null and trim(po_nummer) = trim(new.productieordernr);
    update verspaning_dragers
       set weggehaald_op = greatest(coalesce(new.gestart_op, now()), bijgewerkt),
           weggehaald_door = 'automatisch: gestart op ' || coalesce(new.machine, new.bewerkingsplaats, '')
     where weggehaald_op is null and trim(po_nummer) = trim(new.productieordernr);
  end if;
  return new;
end;
$$;

drop trigger if exists verspaning_order_gestart on order_starts;
create trigger verspaning_order_gestart
  after insert on order_starts
  for each row execute function verspaning_order_gestart();

-- Controle:
-- select column_name from information_schema.columns
--  where table_name in ('verspaning_bundels', 'verspaning_dragers') and column_name like 'weggehaald%';
-- select tgname from pg_trigger where tgname = 'verspaning_order_gestart';
