-- Uitvoeren in Supabase -> SQL Editor (eerst op Productieplanning-TEST).
-- Mag vaker uitgevoerd worden: tabellen en gegevens blijven staan, alleen de
-- toegangsregels (policies) worden weggehaald en opnieuw gezet.
--
-- Gereedschapskosten per order. Drie tabellen:
--   gereedschap_artikelen : lijst met gereedschap (code + omschrijving), zonder prijs
--   gereedschap_boekingen : wie heeft hoeveel van welk gereedschap op welke order geboekt
--   gereedschap_prijzen   : prijs per stuk (FINANCE-gegevens, zie hieronder)
--
-- Toegang, afgesproken met de gebruiker:
--   Gereedschap kiezen en boeken (aantallen, geen bedragen): iedere ingelogde gebruiker.
--   Prijzen en kosten zien (lezen):
--     siddiq.klein@degierdrivesystems.com
--     arjen.vanbergen@degierdrivesystems.com
--     deon.els@degierdrivesystems.com
--     thijs.dejong@degierdrivesystems.com
--     wouter.vanmeijgaarden@degierdrivesystems.com
--   Prijzen aanpassen, gereedschap wijzigen en andermans boekingen verwijderen:
--     alleen siddiq.klein@degierdrivesystems.com
-- Dezelfde adressen moeten in de app staan: BEHEERDER_EMAIL (siddiq) en
-- GEREEDSCAP_KOSTEN_EMAILS (de andere vier) in de secrets.

create table if not exists gereedschap_artikelen (
  code text primary key,
  omschrijving text,
  ingevoerd_door text,
  aangemaakt timestamptz not null default now()
);

create table if not exists gereedschap_boekingen (
  id uuid primary key default gen_random_uuid(),
  ordernummer text not null,
  artikelnummer text,
  code text not null references gereedschap_artikelen(code) on update cascade,
  aantal numeric not null check (aantal > 0),
  geboekt_door text not null,
  geboekt_op timestamptz not null default now()
);
-- Wisselplaten: aantal snijkanten per plaat; bij het boeken: gebruikte snijkanten.
-- (Bij een wisselplaat is "aantal" het totaal aantal platen; de kosten zijn aantal x prijs.)
alter table gereedschap_artikelen add column if not exists is_wisselplaat boolean not null default false;
alter table gereedschap_artikelen add column if not exists snijkanten_per_plaat integer;
alter table gereedschap_boekingen add column if not exists snijkanten_gebruikt integer;

-- Op welke bewerking (bewerkingsplaats) en machine het gereedschap is gebruikt
alter table gereedschap_boekingen add column if not exists bewerkingsplaats text;
alter table gereedschap_boekingen add column if not exists machine text;
create index if not exists gereedschap_boekingen_order on gereedschap_boekingen (ordernummer);

create table if not exists gereedschap_prijzen (
  code text primary key references gereedschap_artikelen(code) on update cascade on delete cascade,
  prijs numeric not null check (prijs >= 0),
  bijgewerkt timestamptz not null default now()
);

alter table gereedschap_artikelen enable row level security;
alter table gereedschap_boekingen enable row level security;
alter table gereedschap_prijzen enable row level security;

drop policy if exists "gereedschap artikelen lezen" on gereedschap_artikelen;
drop policy if exists "gereedschap artikelen toevoegen" on gereedschap_artikelen;
drop policy if exists "gereedschap artikelen wijzigen" on gereedschap_artikelen;
drop policy if exists "gereedschap boekingen lezen" on gereedschap_boekingen;
drop policy if exists "gereedschap boekingen toevoegen" on gereedschap_boekingen;
drop policy if exists "gereedschap boekingen verwijderen" on gereedschap_boekingen;
drop policy if exists "gereedschap prijzen lezen" on gereedschap_prijzen;
drop policy if exists "gereedschap prijzen schrijven" on gereedschap_prijzen;

-- Lijst met gereedschap: iedereen leest en voegt toe; alleen siddiq wijzigt/verwijdert.
create policy "gereedschap artikelen lezen" on gereedschap_artikelen
  for select to authenticated using (true);
create policy "gereedschap artikelen toevoegen" on gereedschap_artikelen
  for insert to authenticated with check (true);
create policy "gereedschap artikelen wijzigen" on gereedschap_artikelen
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
  with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

-- Boekingen: iedereen leest en boekt (alleen onder het eigen adres);
-- verwijderen: de boeker zelf of siddiq.
create policy "gereedschap boekingen lezen" on gereedschap_boekingen
  for select to authenticated using (true);
create policy "gereedschap boekingen toevoegen" on gereedschap_boekingen
  for insert to authenticated
  with check (lower(geboekt_door) = lower(auth.jwt() ->> 'email'));
create policy "gereedschap boekingen verwijderen" on gereedschap_boekingen
  for delete to authenticated
  using (
    lower(geboekt_door) = lower(auth.jwt() ->> 'email')
    or lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
  );

-- Prijzen (finance): lezen door de vijf adressen, schrijven alleen siddiq.
create policy "gereedschap prijzen lezen" on gereedschap_prijzen
  for select to authenticated
  using (lower(auth.jwt() ->> 'email') in (
    'siddiq.klein@degierdrivesystems.com',
    'arjen.vanbergen@degierdrivesystems.com',
    'deon.els@degierdrivesystems.com',
    'thijs.dejong@degierdrivesystems.com',
    'wouter.vanmeijgaarden@degierdrivesystems.com'
  ));
create policy "gereedschap prijzen schrijven" on gereedschap_prijzen
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
  with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

-- Controle: welke toegangsregels staan er nu?
-- select tablename, policyname, cmd from pg_policies where tablename like 'gereedschap_%' order by 1, 2;
