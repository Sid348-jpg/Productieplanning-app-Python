-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren, alleen de toegangsregels
-- (policies) worden weggehaald en opnieuw gezet.
--
-- Uitbesteed werk (harderij, verzinken) uit TOTINKOOP_UB_*.txt, ingelezen door auto_import.py.
-- Geen prijzen in deze tabel (financiële gegevens, zie Basic-Rules 20).
--
-- Toegang (voorstel, nog te bevestigen):
--   lezen: iedereen die ingelogd is
--   schrijven (de automatische import): siddiq.klein@degierdrivesystems.com (beheerder)

create table if not exists uitbesteding (
  sleutel text primary key,
  productienummer text not null,
  inkoopnummer text,
  bewerking text not null default 'Overig',
  omschrijving text,
  leverancier text,
  besteld date,
  verwacht date,
  ontvangen date,
  aantal numeric,
  aantal_ontvangen numeric,
  besteld_ja boolean not null default true,
  "open" boolean not null default true,
  bijgewerkt timestamptz not null default now()
);

-- Voor wie de tabel al eerder aanmaakte:
alter table uitbesteding add column if not exists besteld_ja boolean not null default true;

create index if not exists uitbesteding_productienummer_idx on uitbesteding (productienummer);

alter table uitbesteding enable row level security;

drop policy if exists "uitbesteding lezen" on uitbesteding;
drop policy if exists "uitbesteding schrijven" on uitbesteding;

create policy "uitbesteding lezen" on uitbesteding
  for select to authenticated
  using (true);

create policy "uitbesteding schrijven" on uitbesteding
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com'))
  with check (lower(auth.jwt() ->> 'email') in ('siddiq.klein@degierdrivesystems.com'));
