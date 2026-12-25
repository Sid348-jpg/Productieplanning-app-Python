-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Orders volgen: wie welke order volgt, en per persoon een eigen ntfy-kanaal.
--
-- Toegang (tabellen): iedereen met een account leest en wijzigt alleen de eigen regels.
--   Beheerder (alle regels, ook voor order_volgen.py op de pc):
--   siddiq.klein@degierdrivesystems.com (dezelfde als BEHEERDER_EMAIL in de secrets)

-- Vinkje "Mag orders volgen" (tabblad Gebruikers), standaard uit. Eerst
-- sql/2026-12-gebruikers-toegang.sql uitgevoerd hebben.
alter table gebruikers_toegang add column if not exists mag_volgen boolean not null default false;

create table if not exists order_volgers (
  email text not null,
  bron text not null check (bron in ('verspaning', 'assemblage')),
  productienummer text not null,
  artikelnummer text not null,
  laatste jsonb,            -- wat al gemeld is (vult order_volgen.py)
  aangemaakt timestamptz not null default now(),
  primary key (email, bron, productienummer, artikelnummer)
);

create table if not exists volg_kanalen (
  email text primary key,
  kanaal text not null
);

alter table order_volgers enable row level security;
alter table volg_kanalen enable row level security;

drop policy if exists "eigen gevolgde orders" on order_volgers;
drop policy if exists "eigen volgkanaal" on volg_kanalen;

create policy "eigen gevolgde orders" on order_volgers
  for all to authenticated
  using (lower(email) = lower(auth.jwt() ->> 'email')
         or lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
  with check (lower(email) = lower(auth.jwt() ->> 'email')
         or lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

create policy "eigen volgkanaal" on volg_kanalen
  for all to authenticated
  using (lower(email) = lower(auth.jwt() ->> 'email')
         or lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
  with check (lower(email) = lower(auth.jwt() ->> 'email')
         or lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');
