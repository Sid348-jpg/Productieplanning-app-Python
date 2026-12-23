-- Tijdsanalyse: 'Aangepast in Bemet' (pagina Verspaning > Tijdsanalyse)
-- Uitvoeren in Supabase -> SQL Editor. Veilig om vaker uit te voeren; verwijdert geen gegevens.
--
-- Toegang (afgesproken): alleen siddiq.klein@degierdrivesystems.com (de beheerder)
-- mag deze tabel lezen en vullen. Niemand mag regels wijzigen of verwijderen.

create table if not exists bemet_aanpassingen (
    id bigint generated always as identity primary key,
    artikelnummer text not null,
    soort text not null check (soort in ('instel', 'cyclus')),  -- insteltijd of cyclustijd
    oude_tijd numeric,             -- geplande tijd (instel: minuten, cyclus: sec/stuk)
    advies_tijd numeric,           -- advies van de app (zelfde eenheid)
    aangepast_op timestamptz not null default now(),
    aangepast_door text default (auth.jwt() ->> 'email')
);
-- Werkplek van de bewerking (een artikel kan op meer werkplekken bewerkt worden).
-- Leeg (oude regels) = geldt voor alle werkplekken van het artikel.
alter table bemet_aanpassingen add column if not exists bewerkingsplaats text;
create index if not exists bemet_aanpassingen_artikel on bemet_aanpassingen (artikelnummer, soort, aangepast_op desc);

alter table bemet_aanpassingen enable row level security;

drop policy if exists "bemet aanpassingen lezen" on bemet_aanpassingen;
create policy "bemet aanpassingen lezen" on bemet_aanpassingen
    for select to authenticated
    using (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

drop policy if exists "bemet aanpassingen invullen" on bemet_aanpassingen;
create policy "bemet aanpassingen invullen" on bemet_aanpassingen
    for insert to authenticated
    with check (lower(auth.jwt() ->> 'email') = 'siddiq.klein@degierdrivesystems.com');

-- Controle: deze query moet 8 regels tonen
select column_name, data_type
from information_schema.columns
where table_name = 'bemet_aanpassingen'
order by ordinal_position;
