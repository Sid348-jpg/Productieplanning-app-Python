-- Uitvoeren in Supabase -> SQL Editor (eerst op Productieplanning-TEST).
-- Mag vaker uitgevoerd worden; er gaat niets weg.
--
-- Barcodes van doosjes: het getal van de barcode hoort bij een gereedschap.
-- Iedereen leest en koppelt een nieuwe barcode; alleen siddiq wijzigt of verwijdert.
create table if not exists gereedschap_barcodes (
  barcode text primary key,
  code text not null references gereedschap_artikelen(code) on update cascade on delete cascade,
  ingevoerd_door text,
  aangemaakt timestamptz not null default now()
);
create index if not exists gereedschap_barcodes_code on gereedschap_barcodes (code);

alter table gereedschap_barcodes enable row level security;
drop policy if exists "gereedschap barcodes lezen" on gereedschap_barcodes;
drop policy if exists "gereedschap barcodes toevoegen" on gereedschap_barcodes;
drop policy if exists "gereedschap barcodes wijzigen" on gereedschap_barcodes;
create policy "gereedschap barcodes lezen" on gereedschap_barcodes
  for select to authenticated using (true);
create policy "gereedschap barcodes toevoegen" on gereedschap_barcodes
  for insert to authenticated with check (true);
create policy "gereedschap barcodes wijzigen" on gereedschap_barcodes
  for all to authenticated
  using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
  with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');
