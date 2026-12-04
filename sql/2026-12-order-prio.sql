-- Prio van productieorders in de planning (venster Order starten/stoppen)
-- Uitvoeren in Supabase -> SQL Editor. Veilig om vaker uit te voeren; verwijdert geen gegevens.
--
-- Toegang (afgesproken):
--   - iedereen die ingelogd is: lezen (de prio-pil staat in de planning)
--   - prio aanpassen (toevoegen, wijzigen, terug naar automatisch = regel weghalen):
--     alleen siddiq.klein@degierdrivesystems.com
--
-- Zonder deze tabel werkt de app gewoon: dan geldt alleen de automatische prio.

create table if not exists order_prio (
    productieordernr text primary key,          -- zonder /001
    prio smallint not null check (prio between 0 and 3),  -- 0 = geen prio
    aangepast_door text default (auth.jwt() ->> 'email'),
    aangepast_op timestamptz not null default now()
);

alter table order_prio enable row level security;

drop policy if exists "order prio lezen" on order_prio;
create policy "order prio lezen" on order_prio
    for select to authenticated using (true);

drop policy if exists "order prio toevoegen" on order_prio;
create policy "order prio toevoegen" on order_prio
    for insert to authenticated
    with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

drop policy if exists "order prio wijzigen" on order_prio;
create policy "order prio wijzigen" on order_prio
    for update to authenticated
    using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com')
    with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

drop policy if exists "order prio verwijderen" on order_prio;
create policy "order prio verwijderen" on order_prio
    for delete to authenticated
    using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');
