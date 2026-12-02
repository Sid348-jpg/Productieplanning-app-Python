-- Gereedschap testen: benchmark vrij te kiezen.
-- Eenmalig uitvoeren in Supabase (SQL Editor), VOORDAT de nieuwe versie live gaat.
--
-- 1. Kolom benchmark_id: met welke benchmark een test vergeleken wordt.
--    Zelfde type als de kolom id (getal of uuid, wordt hier opgezocht).
--    Wordt de benchmark verwijderd, dan wordt benchmark_id leeg.
do $$
declare
    id_type text;
begin
    select format_type(atttypid, atttypmod) into id_type
    from pg_attribute
    where attrelid = 'public.gereedschap_testen'::regclass and attname = 'id';

    execute format(
        'alter table public.gereedschap_testen
           add column if not exists benchmark_id %s
           references public.gereedschap_testen(id) on delete set null',
        id_type
    );
end $$;

-- 2. Functie waarmee iedere ingelogde gebruiker ALLEEN is_benchmark en
--    benchmark_id mag wijzigen. Andere velden wijzigen blijft voorbehouden
--    aan de beheerder (bestaande rechten blijven ongewijzigd).
create or replace function public.gereedschap_benchmark_instellen(
    p_test_id text,
    p_is_benchmark boolean default null,
    p_benchmark_id text default null,
    p_benchmark_wissen boolean default false
) returns void
language plpgsql
security definer
set search_path = public
as $$
begin
    if auth.uid() is null then
        raise exception 'Niet ingelogd';
    end if;
    if p_benchmark_id is not null and p_benchmark_id = p_test_id then
        raise exception 'Een test kan niet met zichzelf vergeleken worden';
    end if;

    update gereedschap_testen set
        is_benchmark = coalesce(p_is_benchmark, is_benchmark),
        benchmark_id = case
            when p_benchmark_wissen then null
            when p_benchmark_id is null then benchmark_id
            else (select b.id from gereedschap_testen b where b.id::text = p_benchmark_id)
        end
    where id::text = p_test_id;
end $$;

revoke all on function public.gereedschap_benchmark_instellen(text, boolean, text, boolean) from public, anon;
grant execute on function public.gereedschap_benchmark_instellen(text, boolean, text, boolean) to authenticated;
