-- LET OP: uitvoeren in het Supabase-project van de KLANTENAPP (klantenapp),
-- NOOIT in het project Productieplanning. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
--
-- Toegang:
--   Klant: leest alleen de zichtbare orders van de eigen klantnaam, en alleen zolang de toegang
--   actief is. Een klant kan niets wijzigen.
--   Klant: leest ook naam, telefoon en e-mail van de verkoper die hem uitnodigde, van niemand anders.
--   siddiq.klein@degierdrivesystems.com en de verkoop: via de interne app (servicesleutel), dus
--   zonder eigen account in deze database.
-- Zet ook in Supabase uit: Authentication -> Sign In / Providers -> "Allow new users to sign up".

-- Vangnet: stop als dit per ongeluk de database van de productieplanning is
do $$
begin
  if to_regclass('public.gegevens') is not null then
    raise exception 'Verkeerd project: hier staat de productieplanning. Kies het project van de klantenapp.';
  end if;
end $$;

-- Wie bij welke klant hoort
create table if not exists public.klant_gebruikers (
  user_id uuid primary key references auth.users (id) on delete cascade,
  email text not null unique,
  klant text not null,                 -- precies zoals Klantnaam in Bemet
  actief boolean not null default true,
  uitgenodigd_door text not null,
  uitgenodigd_op timestamptz not null default now()
);

-- Wat de klant ziet; klant_doorgeven.py (pc) vult dit
create table if not exists public.klant_orders (
  productienummer text not null,
  artikelnummer text not null,
  klant text not null,
  project text not null default '',
  omschrijving text not null default '',
  aantal integer not null default 0,
  leverdatum date,                     -- de datum die de klant mag zien
  status text not null check (status in ('Gepland', 'In productie', 'Gereed', 'Verzonden')),
  verzonden_op date,
  zichtbaar boolean not null default true,
  bijgewerkt timestamptz not null default now(),
  primary key (productienummer, artikelnummer)
);
create index if not exists klant_orders_klant on public.klant_orders (klant);

-- Potmeter en tandwielset bij de motor, en of het de motor/THG zelf is of een ander artikel uit het project
alter table public.klant_orders add column if not exists potmeter text not null default '';
alter table public.klant_orders add column if not exists tandwielset text not null default '';
alter table public.klant_orders add column if not exists hoofdproduct boolean not null default true;

-- Gewijzigde leverdatums die de verkoop nog moet goedkeuren (niet leesbaar voor klanten)
create table if not exists public.leverdatum_voorstellen (
  productienummer text not null,
  artikelnummer text not null,
  leverdatum date not null,
  aangemaakt timestamptz not null default now(),
  primary key (productienummer, artikelnummer),
  foreign key (productienummer, artikelnummer)
    references public.klant_orders (productienummer, artikelnummer) on delete cascade
);

-- Is de verkoop al gemeld (pushmelding) dat deze datum wacht? klant_doorgeven.py (pc) houdt dit bij
alter table public.leverdatum_voorstellen add column if not exists gemeld boolean not null default false;

-- Contactgegevens die de klant ziet; de verkoop vult de eigen gegevens in op de pagina Klanten
create table if not exists public.verkopers (
  email text primary key,              -- zelfde adres als klant_gebruikers.uitgenodigd_door
  naam text not null,
  telefoon text not null,
  bijgewerkt timestamptz not null default now()
);

alter table public.klant_gebruikers enable row level security;
alter table public.klant_orders enable row level security;
alter table public.leverdatum_voorstellen enable row level security;
alter table public.verkopers enable row level security;

-- Eerst alle rechten weg, daarna alleen lezen wat de klant nodig heeft
revoke all on public.klant_gebruikers, public.klant_orders, public.leverdatum_voorstellen, public.verkopers
  from public, anon, authenticated;
grant select (user_id, klant, actief, uitgenodigd_door) on public.klant_gebruikers to authenticated;
grant select (productienummer, artikelnummer, klant, project, omschrijving, aantal, leverdatum,
              status, verzonden_op, zichtbaar, bijgewerkt, potmeter, tandwielset, hoofdproduct) on public.klant_orders to authenticated;
grant select (email, naam, telefoon) on public.verkopers to authenticated;
grant select, insert, update, delete
  on public.klant_gebruikers, public.klant_orders, public.leverdatum_voorstellen, public.verkopers to service_role;

drop policy if exists "klant leest eigen koppeling" on public.klant_gebruikers;
drop policy if exists "klant leest eigen orders" on public.klant_orders;
drop policy if exists "klant leest eigen verkoper" on public.verkopers;

create policy "klant leest eigen koppeling" on public.klant_gebruikers
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy "klant leest eigen orders" on public.klant_orders
  for select to authenticated
  using (zichtbaar and klant in (select g.klant from public.klant_gebruikers g
                                 where g.user_id = (select auth.uid()) and g.actief));

create policy "klant leest eigen verkoper" on public.verkopers
  for select to authenticated
  using (email in (select g.uitgenodigd_door from public.klant_gebruikers g
                   where g.user_id = (select auth.uid()) and g.actief));
