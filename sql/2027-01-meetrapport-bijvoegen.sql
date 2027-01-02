-- Meetrapport later bijvoegen bij een registratie die al is opgeslagen.
-- Afgesproken met de gebruiker: iedereen die is ingelogd mag een rapport TOEVOEGEN.
-- Wijzigen en verwijderen van registraties blijft alleen voor
--   siddiq.klein@degierdrivesystems.com (bestaande regels, niet aangepast).
-- Veilig om vaker uit te voeren; er wordt niets verwijderd.

create or replace function public.meetrapport_bijvoegen(p_registratie bigint, p_bestanden jsonb)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
    b jsonb;
    nieuw jsonb := '[]'::jsonb;
    aantal integer;
begin
    if auth.uid() is null then
        raise exception 'Niet ingelogd';
    end if;
    if p_bestanden is null or jsonb_typeof(p_bestanden) <> 'array'
       or jsonb_array_length(p_bestanden) = 0 then
        raise exception 'Geen bestanden';
    end if;
    for b in select value from jsonb_array_elements(p_bestanden) loop
        -- Alleen bestanden die echt in de opslag 'meetrapporten' staan
        if not exists (
            select 1 from storage.objects o
             where o.bucket_id = 'meetrapporten' and o.name = b ->> 'pad'
        ) then
            raise exception 'Bestand niet gevonden in de opslag';
        end if;
        nieuw := nieuw || jsonb_build_array(
            jsonb_build_object('naam', coalesce(b ->> 'naam', b ->> 'pad'), 'pad', b ->> 'pad'));
    end loop;
    -- Alleen de lijst met meetrapporten wordt langer; de rest van de regel blijft gelijk
    update public.afkeur_registraties
       set meetrapporten = coalesce(meetrapporten, '[]'::jsonb) || nieuw
     where id = p_registratie
    returning jsonb_array_length(meetrapporten) into aantal;
    if not found then
        raise exception 'Registratie niet gevonden';
    end if;
    return aantal;
end;
$$;

revoke all on function public.meetrapport_bijvoegen(bigint, jsonb) from public, anon;
grant execute on function public.meetrapport_bijvoegen(bigint, jsonb) to authenticated;
