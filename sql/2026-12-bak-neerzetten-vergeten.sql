-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren en er wordt niets gewist.
-- Eerst sql/2026-12-bakken-en-status-herstellen.sql (moet al gedaan zijn).
--
-- Dashboard, "Nog te verplaatsen": ook orders waarvan een bewerking gereed is, maar waarvan nergens een bak staat.
--
-- Toegang, afgesproken met de gebruiker (verandert niet, hetzelfde vinkje als voor herplaatsen):
--   mag_bakken_herplaatsen: siddiq.klein@degierdrivesystems.com (altijd) en wie dit vinkje heeft

-- Bak van een order neerzetten op een parkeerplaats. p_al_weg = true: de bak hoeft daar niet meer te staan;
-- dan wordt alleen bewaard dat iemand dit gemeld heeft (regel is meteen weggehaald), zodat de order van de lijst gaat.
-- Geeft false als er intussen al een bak van deze order staat.
create or replace function zet_vergeten_bak(
  p_po_nummer text, p_artikel text, p_locatie text, p_aantal integer, p_al_weg boolean default false
)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_email text := lower(coalesce(auth.jwt() ->> 'email', ''));
  v_order text := trim(split_part(coalesce(p_po_nummer, ''), '/', 1));
  v_planning jsonb;
begin
  if v_email <> 'siddiq.klein@degierdrivesystems.com' and not exists (
    select 1 from gebruikers_toegang g where lower(g.email) = v_email and g.mag_bakken_herplaatsen
  ) then
    raise exception 'Geen recht om bakken te herplaatsen';
  end if;
  if v_order = '' or coalesce(trim(p_artikel), '') = '' or p_aantal is null or p_aantal not between 1 and 99 then
    raise exception 'Order, artikel of aantal bakken klopt niet';
  end if;
  if p_locatie is null or p_locatie !~ '^(HALF-(0[1-9]|10)|(P200|GEREED|UBH|UBV)-[1-8]|WAS001-[1-6])$' then
    raise exception 'Geen parkeerplaats';
  end if;

  -- Er moet een bewerking gereed zijn: gereedgemeld in de app, of uit de weekbezetting verdwenen (Bemet)
  if not exists (
    select 1 from afkeur_registraties a
     where a.gereed and trim(split_part(a.productieordernr, '/', 1)) = v_order
  ) then
    select to_jsonb(g.data) into v_planning from gegevens g where g.naam = 'weekbezetting';
    if v_planning is null or jsonb_typeof(v_planning) <> 'array' or jsonb_array_length(v_planning) = 0 then
      raise exception 'De planning is leeg: niet te zien of er een bewerking gereed is';
    end if;
    if not exists (
      select 1
        from gegevens g, jsonb_array_elements(to_jsonb(g.data)) r, jsonb_array_elements(r -> 'ops') b
       where g.naam = 'routes' and trim(split_part(r ->> 'po', '/', 1)) = v_order
         and not exists (
           select 1 from jsonb_array_elements(v_planning) w
            where trim(split_part(w ->> 'productienummer', '/', 1)) = v_order
              and upper(trim(w ->> 'plaats')) = upper(trim(b ->> 'plaats'))
         )
    ) then
      raise exception 'Van deze order is nog geen bewerking gereed';
    end if;
  end if;

  -- Zelfde slot als zet_bak_na_gereed: nooit dubbel neerzetten
  perform pg_advisory_xact_lock(hashtext('zet_bak_na_gereed'), hashtext(v_order));
  if exists (
    select 1 from verspaning_dragers d
     where d.weggehaald_op is null and trim(split_part(d.po_nummer, '/', 1)) = v_order
  ) then
    return false;
  end if;

  insert into verspaning_dragers
    (locatie, soort, artikelnummer, po_nummer, aantal, geplaatst_door, bijgewerkt, weggehaald_op, weggehaald_door)
  values (p_locatie, 'bak', trim(p_artikel), trim(p_po_nummer), p_aantal,
          case when p_al_weg then 'gemeld als al weg: ' else 'alsnog neergezet: ' end || v_email, now(),
          case when p_al_weg then now() end, case when p_al_weg then 'gemeld als al weg: ' || v_email end);
  return true;
end;
$$;

revoke all on function zet_vergeten_bak(text, text, text, integer, boolean) from public, anon;
grant execute on function zet_vergeten_bak(text, text, text, integer, boolean) to authenticated;

-- Controle:
-- select proname from pg_proc where proname = 'zet_vergeten_bak';
