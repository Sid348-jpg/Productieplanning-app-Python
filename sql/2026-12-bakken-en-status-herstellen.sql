-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren en er wordt niets gewist.
-- Eerst sql/2026-12-bak-na-gereedmelden.sql (moet al gedaan zijn).
--
-- Dashboard: "Nog te verplaatsen" (bakken) en "Status herstellen" (bewerking terug op Gepland).
--
-- Toegang, afgesproken met de gebruiker: twee aparte vinkjes, standaard "nee" voor iedereen
--   mag_bakken_herplaatsen: siddiq.klein@degierdrivesystems.com (altijd) en wie dit vinkje heeft
--   mag_status_herstellen:  siddiq.klein@degierdrivesystems.com (altijd) en wie dit vinkje heeft
--   De beheerder zet de vinkjes zelf bij Beheer > Gebruikers.
--   Met de hand plaatsen / weghalen (mag_plaatsen) verandert NIET.

alter table gebruikers_toegang add column if not exists mag_bakken_herplaatsen boolean not null default false;
alter table gebruikers_toegang add column if not exists mag_status_herstellen boolean not null default false;

-- 1. Bak herplaatsen (p_locatie) of alleen weghalen (p_locatie leeg). De oude regel blijft bewaard.
--    Alleen als de bewerking van die parkeerplaats gereed is: gereedgemeld in de app, of niet meer in de
--    weekbezetting (Bemet). Geeft false als de bak intussen al weg was.
create or replace function herplaats_bak(p_id bigint, p_locatie text, p_aantal integer)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_email text := lower(coalesce(auth.jwt() ->> 'email', ''));
  v_bak verspaning_dragers%rowtype;
  v_order text;
  v_plaatsen text[];
  v_planning jsonb;
begin
  if v_email <> 'siddiq.klein@degierdrivesystems.com' and not exists (
    select 1 from gebruikers_toegang g where lower(g.email) = v_email and g.mag_bakken_herplaatsen
  ) then
    raise exception 'Geen recht om bakken te herplaatsen';
  end if;
  if p_locatie is not null and p_locatie !~ '^(HALF-(0[1-9]|10)|(P200|GEREED|UBH|UBV)-[1-8]|WAS001-[1-6])$' then
    raise exception 'Geen parkeerplaats';
  end if;
  if p_locatie is not null and (p_aantal is null or p_aantal not between 1 and 99) then
    raise exception 'Aantal bakken klopt niet';
  end if;

  select * into v_bak from verspaning_dragers where id = p_id and weggehaald_op is null for update;
  if not found then
    return false;
  end if;
  v_order := trim(split_part(coalesce(v_bak.po_nummer, ''), '/', 1));
  v_plaatsen := case split_part(v_bak.locatie, '-', 1)
    when 'HALF' then array['VT003', 'VT004']
    when 'P200' then array['VT002']
    when 'WAS001' then array['WAS001', 'WAS002']
  end;
  if v_order = '' or v_bak.soort <> 'bak' or v_plaatsen is null then
    raise exception 'Deze bak staat niet op een parkeerplaats van een bewerkingsplaats';
  end if;

  if not exists (
    select 1 from afkeur_registraties a
     where a.gereed and trim(split_part(a.productieordernr, '/', 1)) = v_order
       and upper(trim(a.bewerkingsplaats)) = any (v_plaatsen)
  ) then
    select to_jsonb(g.data) into v_planning from gegevens g where g.naam = 'weekbezetting';
    if v_planning is null or jsonb_typeof(v_planning) <> 'array' or jsonb_array_length(v_planning) = 0 then
      raise exception 'De planning is leeg: niet te zien of de bewerking gereed is';
    end if;
    if exists (
      select 1 from jsonb_array_elements(v_planning) r
       where trim(split_part(r ->> 'productienummer', '/', 1)) = v_order
         and upper(trim(r ->> 'plaats')) = any (v_plaatsen)
    ) then
      raise exception 'De bewerking van deze parkeerplaats is nog niet gereed';
    end if;
  end if;

  update verspaning_dragers
     set weggehaald_op = greatest(now(), bijgewerkt),
         weggehaald_door = case when p_locatie is null then 'hersteld: ' else 'herplaatst: ' end || v_email
   where id = p_id;
  if p_locatie is not null then
    insert into verspaning_dragers (locatie, soort, artikelnummer, po_nummer, aantal, geplaatst_door, bijgewerkt)
    values (p_locatie, 'bak', v_bak.artikelnummer, v_bak.po_nummer, p_aantal, 'herplaatst: ' || v_email, now());
  end if;
  return true;
end;
$$;

revoke all on function herplaats_bak(bigint, text, integer) from public, anon;
grant execute on function herplaats_bak(bigint, text, integer) to authenticated;

-- 2. Per ongeluk gestarte bewerking terug op Gepland. p_ids: alle starts van die bewerking.
--    De starts blijven bewaard; ze tellen alleen niet meer mee voor de status (buiten_status).
create or replace function zet_bewerking_op_gepland(p_ids bigint[])
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  v_email text := lower(coalesce(auth.jwt() ->> 'email', ''));
  v_aantal integer;
begin
  if v_email <> 'siddiq.klein@degierdrivesystems.com' and not exists (
    select 1 from gebruikers_toegang g where lower(g.email) = v_email and g.mag_status_herstellen
  ) then
    raise exception 'Geen recht om de status te herstellen';
  end if;
  perform 1 from order_starts where id = any (p_ids) for update;
  if exists (select 1 from order_starts where id = any (p_ids) and gestopt_op is null) then
    raise exception 'Deze bewerking loopt nog: stop hem eerst';
  end if;
  if exists (
    select 1 from order_starts s join afkeur_registraties a
      on trim(split_part(a.productieordernr, '/', 1)) = trim(split_part(s.productieordernr, '/', 1))
     and upper(trim(a.bewerkingsplaats)) = upper(trim(s.bewerkingsplaats))
     where s.id = any (p_ids) and a.gereed
  ) then
    raise exception 'Deze bewerking is al gereedgemeld';
  end if;
  update order_starts set buiten_status = true
   where id = any (p_ids) and coalesce(buiten_status, false) = false;
  get diagnostics v_aantal = row_count;
  return v_aantal;
end;
$$;

revoke all on function zet_bewerking_op_gepland(bigint[]) from public, anon;
grant execute on function zet_bewerking_op_gepland(bigint[]) to authenticated;

-- Controle:
-- select proname from pg_proc where proname in ('herplaats_bak', 'zet_bewerking_op_gepland');
-- select email, mag_bakken_herplaatsen, mag_status_herstellen from gebruikers_toegang order by email;
