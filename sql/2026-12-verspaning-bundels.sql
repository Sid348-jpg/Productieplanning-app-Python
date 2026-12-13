-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: de tabel en de gegevens blijven staan, alleen de
-- toegangsregels (policies) worden weggehaald en opnieuw gezet.
--
-- Plattegrond verspaning: bundels materiaal in de stellingen (VSA-.., VSB-..).
-- Per plek kunnen meerdere bundels liggen, daarom een eigen tabel (logistiek_bakken
-- kan maar één ding per plek bewaren).
--
-- Toegang, afgesproken met de gebruiker:
--   lezen: iedereen die ingelogd is
--   opslaan / weghalen: alleen siddiq.klein@degierdrivesystems.com

create table if not exists verspaning_bundels (
  id bigint generated always as identity primary key,
  locatie text not null,
  materiaalsoort text not null,
  diameter numeric not null check (diameter > 0),   -- mm
  lengte numeric not null check (lengte > 0),       -- mm
  aantal numeric not null check (aantal > 0),       -- aantal staven (lengtes)
  po_nummer text not null default '',
  artikelnummer text not null default '',
  geplaatst_door text,
  bijgewerkt timestamptz not null default now()
);
create index if not exists verspaning_bundels_locatie on verspaning_bundels (locatie);

alter table verspaning_bundels enable row level security;

drop policy if exists "bundels lezen" on verspaning_bundels;
drop policy if exists "bundels schrijven" on verspaning_bundels;

create policy "bundels lezen" on verspaning_bundels
  for select to authenticated
  using (true);

create policy "bundels schrijven" on verspaning_bundels
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com'))
  with check (lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com'));

-- Bundels die al via de vorige versie in logistiek_bakken lagen, overzetten (eenmalig, mag vaker).
insert into verspaning_bundels (locatie, materiaalsoort, diameter, lengte, aantal, artikelnummer, geplaatst_door)
select locatie, materiaalsoort, diameter, lengte, aantal, coalesce(artikelnummer, ''), geplaatst_door
from logistiek_bakken
where locatie ~ '^VS[A-Z]-' and materiaalsoort is not null and diameter > 0 and lengte > 0 and aantal > 0;
delete from logistiek_bakken where locatie ~ '^VS[A-Z]-' and materiaalsoort is not null;

-- Controle:
-- select policyname, cmd, qual from pg_policies where tablename = 'verspaning_bundels';
-- select * from verspaning_bundels order by locatie;
