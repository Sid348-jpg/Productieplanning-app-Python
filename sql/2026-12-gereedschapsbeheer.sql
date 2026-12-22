-- Gereedschapsbeheer frezerij: samengestelde houders en waar ze liggen (machine of Kardex).
-- Uitvoeren in Supabase (SQL Editor) NA sql/2026-12-gebruikers-toegang.sql.
-- Mag vaker uitgevoerd worden; er gaat niets weg.
--
-- Rechten (afgesproken met de gebruiker):
--   * iedere ingelogde gebruiker: bekijken en verplaatsen;
--   * toevoegen, wijzigen, verwijderen: de beheerder siddiq.klein@degierdrivesystems.com
--     en wie in de app het vinkje krijgt (Beheer > Gebruikers).

alter table public.gebruikers_toegang
    add column if not exists mag_gereedschap boolean not null default false;

create table if not exists public.gereedschap_houders (
    id uuid primary key default gen_random_uuid(),
    nummer text not null,
    opname text,
    spansysteem text,
    soort text,
    diameter numeric,
    hoekradius numeric,
    aantal_tanden integer,
    uitsteeklengte numeric,
    totale_lengte numeric,
    toolcode text,
    omschrijving text,
    machine text,
    magazijnnummer integer,
    kardex_la integer,
    kardex_plek integer,
    aangemaakt timestamptz not null default now(),
    -- precies één plek: in een machine (met magazijnnummer) of in de Kardex (la en plek)
    constraint gereedschap_houders_een_plek check (
        (machine is not null and magazijnnummer is not null
            and kardex_la is null and kardex_plek is null)
        or (machine is null and magazijnnummer is null
            and kardex_la is not null and kardex_plek is not null)
    )
);
create unique index if not exists gereedschap_houders_nummer
    on public.gereedschap_houders (lower(nummer));
create unique index if not exists gereedschap_houders_in_machine
    on public.gereedschap_houders (machine, magazijnnummer);
create unique index if not exists gereedschap_houders_in_kardex
    on public.gereedschap_houders (kardex_la, kardex_plek);

create table if not exists public.gereedschap_verplaatsingen (
    id uuid primary key default gen_random_uuid(),
    houder_id uuid not null references public.gereedschap_houders (id) on delete cascade,
    van text,
    naar text,
    door text,
    op timestamptz not null default now()
);

alter table public.gereedschap_houders enable row level security;
alter table public.gereedschap_verplaatsingen enable row level security;

drop policy if exists "houders lezen" on public.gereedschap_houders;
drop policy if exists "houders beheren" on public.gereedschap_houders;
drop policy if exists "verplaatsingen lezen" on public.gereedschap_verplaatsingen;

create policy "houders lezen" on public.gereedschap_houders
    for select to authenticated using (true);
create policy "houders beheren" on public.gereedschap_houders
    for all to authenticated
    using (
        lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
        or exists (select 1 from public.gebruikers_toegang g
                   where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_gereedschap)
    )
    with check (
        lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com'
        or exists (select 1 from public.gebruikers_toegang g
                   where lower(g.email) = lower(auth.jwt() ->> 'email') and g.mag_gereedschap)
    );
create policy "verplaatsingen lezen" on public.gereedschap_verplaatsingen
    for select to authenticated using (true);

-- Verplaatsen mag iedereen die is ingelogd: alleen de plek verandert, en er wordt
-- bewaard wie het deed. (Rechtstreeks wijzigen van een houder mag niet iedereen.)
create or replace function public.gereedschap_houder_verplaats(
    p_id uuid, p_machine text, p_magazijnnummer integer, p_la integer, p_plek integer)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
    oud public.gereedschap_houders;
begin
    if auth.jwt() ->> 'email' is null then
        raise exception 'Niet ingelogd';
    end if;
    select * into oud from public.gereedschap_houders where id = p_id for update;
    if not found then
        raise exception 'Houder niet gevonden';
    end if;
    update public.gereedschap_houders
       set machine = p_machine, magazijnnummer = p_magazijnnummer,
           kardex_la = p_la, kardex_plek = p_plek
     where id = p_id;
    insert into public.gereedschap_verplaatsingen (houder_id, van, naar, door)
    values (
        p_id,
        case when oud.machine is not null
             then oud.machine || ', magazijn ' || oud.magazijnnummer
             else 'Kardex la ' || oud.kardex_la || ', plek ' || oud.kardex_plek end,
        case when p_machine is not null
             then p_machine || ', magazijn ' || p_magazijnnummer
             else 'Kardex la ' || p_la || ', plek ' || p_plek end,
        auth.jwt() ->> 'email');
end;
$$;
revoke all on function public.gereedschap_houder_verplaats(uuid, text, integer, integer, integer) from public, anon;
grant execute on function public.gereedschap_houder_verplaats(uuid, text, integer, integer, integer) to authenticated;
