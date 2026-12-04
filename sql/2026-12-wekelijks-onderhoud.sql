-- Wekelijks onderhoud (pagina Onderhoud > Wekelijks onderhoud)
-- Uitvoeren in Supabase -> SQL Editor. Veilig om vaker uit te voeren; verwijdert geen gegevens.
--
-- Toegang (afgesproken):
--   - iedereen die ingelogd is: lezen, afvinklijst invullen, verantwoordelijke invullen,
--     foto's uploaden, 'monteur ingezet' melden, rood -> storingsmelding
--   - verwijderen: alleen siddiq.klein@degierdrivesystems.com

-- ---------- Tabellen ----------

create table if not exists onderhoud_controles (
    id bigint generated always as identity primary key,
    week text not null,                         -- bijv. 2026-W49
    bewerkingsplaats text not null,             -- bijv. DR0042
    machine text not null,                      -- bijv. Sprint 65-2
    afgevinkt jsonb not null default '[]'::jsonb,   -- sleutels van de afgevinkte punten
    koelvloeistof_procent numeric,
    status text not null check (status in ('groen', 'oranje', 'rood')),
    toelichting text,                           -- wat is er aan de hand (oranje/rood)
    risico text,                                -- wat kan later problemen geven
    eigen_punt text,                            -- eigen opmerking
    fotos jsonb not null default '[]'::jsonb,   -- [{naam, pad, type, punt}]
    ingevuld_door text not null,
    ingevuld_door_email text default (auth.jwt() ->> 'email'),
    ingevuld_op timestamptz not null default now(),
    storing_id bigint,                          -- melding in storingen bij rood
    monteur_ingezet_door text,
    monteur_ingezet_op timestamptz,
    laatste_mail_op date
);
create index if not exists onderhoud_controles_machine on onderhoud_controles (machine, ingevuld_op desc);

create table if not exists onderhoud_verantwoordelijken (
    machine text primary key,
    verantwoordelijke text not null,
    bijgewerkt timestamptz not null default now()
);

alter table onderhoud_controles enable row level security;
alter table onderhoud_verantwoordelijken enable row level security;

drop policy if exists "onderhoud lezen" on onderhoud_controles;
create policy "onderhoud lezen" on onderhoud_controles
    for select to authenticated using (true);
drop policy if exists "onderhoud invullen" on onderhoud_controles;
create policy "onderhoud invullen" on onderhoud_controles
    for insert to authenticated with check (true);
drop policy if exists "onderhoud bijwerken" on onderhoud_controles;
create policy "onderhoud bijwerken" on onderhoud_controles
    for update to authenticated using (true) with check (true);
drop policy if exists "onderhoud verwijderen" on onderhoud_controles;
create policy "onderhoud verwijderen" on onderhoud_controles
    for delete to authenticated
    using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

drop policy if exists "verantwoordelijken lezen" on onderhoud_verantwoordelijken;
create policy "verantwoordelijken lezen" on onderhoud_verantwoordelijken
    for select to authenticated using (true);
drop policy if exists "verantwoordelijken invullen" on onderhoud_verantwoordelijken;
create policy "verantwoordelijken invullen" on onderhoud_verantwoordelijken
    for insert to authenticated with check (true);
drop policy if exists "verantwoordelijken wijzigen" on onderhoud_verantwoordelijken;
create policy "verantwoordelijken wijzigen" on onderhoud_verantwoordelijken
    for update to authenticated using (true) with check (true);
drop policy if exists "verantwoordelijken verwijderen" on onderhoud_verantwoordelijken;
create policy "verantwoordelijken verwijderen" on onderhoud_verantwoordelijken
    for delete to authenticated using (true);

-- ---------- Foto's ----------

insert into storage.buckets (id, name, public)
values ('onderhoudsfotos', 'onderhoudsfotos', false)
on conflict (id) do nothing;

drop policy if exists "onderhoudsfotos lezen" on storage.objects;
create policy "onderhoudsfotos lezen" on storage.objects
    for select to authenticated using (bucket_id = 'onderhoudsfotos');
drop policy if exists "onderhoudsfotos uploaden" on storage.objects;
create policy "onderhoudsfotos uploaden" on storage.objects
    for insert to authenticated with check (bucket_id = 'onderhoudsfotos');
drop policy if exists "onderhoudsfotos verwijderen" on storage.objects;
create policy "onderhoudsfotos verwijderen" on storage.objects
    for delete to authenticated
    using (bucket_id = 'onderhoudsfotos'
           and lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

-- ---------- Rood -> storingsmelding ----------
-- Alleen de storingsmelders mogen zelf in 'storingen' schrijven. Deze functie
-- maakt namens iedereen die ingelogd is een melding aan, maar alleen voor een
-- rode controle die nog geen melding heeft.

create or replace function onderhoud_rood_melden(p_controle bigint)
returns bigint
language plpgsql
security definer
set search_path = public
as $$
declare
    c onderhoud_controles;
    nieuw_id bigint;
begin
    if auth.role() <> 'authenticated' then
        raise exception 'Niet ingelogd';
    end if;
    select * into c from onderhoud_controles where id = p_controle for update;
    if not found or c.status <> 'rood' then
        raise exception 'Geen rode controle';
    end if;
    if c.storing_id is not null then
        return c.storing_id;
    end if;
    insert into storingen (bewerkingsplaats, machine, soort, oorzaak, omschrijving,
                           start_tijd, gemeld_door, status, fotos)
    values (c.bewerkingsplaats,
            case when c.bewerkingsplaats in ('DR0042', 'DR0043') then c.machine else c.bewerkingsplaats end,
            'Storing', 'Machinestoring',
            'Wekelijks onderhoud (rood): ' || coalesce(c.toelichting, ''),
            c.ingevuld_op, c.ingevuld_door, 'Open', '[]'::jsonb)
    returning id into nieuw_id;
    update onderhoud_controles set storing_id = nieuw_id where id = p_controle;
    return nieuw_id;
end;
$$;

-- 'Monteur ingezet': dagelijkse mail stopt, de storing gaat naar In behandeling.
create or replace function onderhoud_monteur_ingezet(p_controle bigint, p_naam text)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
    c onderhoud_controles;
begin
    if auth.role() <> 'authenticated' then
        raise exception 'Niet ingelogd';
    end if;
    if coalesce(trim(p_naam), '') = '' then
        raise exception 'Naam ontbreekt';
    end if;
    update onderhoud_controles
       set monteur_ingezet_door = trim(p_naam), monteur_ingezet_op = now()
     where id = p_controle and status = 'rood'
    returning * into c;
    if c.storing_id is not null then
        update storingen set status = 'In behandeling'
         where id = c.storing_id and status = 'Open';
    end if;
end;
$$;

revoke all on function onderhoud_rood_melden(bigint) from public, anon;
revoke all on function onderhoud_monteur_ingezet(bigint, text) from public, anon;
grant execute on function onderhoud_rood_melden(bigint) to authenticated;
grant execute on function onderhoud_monteur_ingezet(bigint, text) to authenticated;
