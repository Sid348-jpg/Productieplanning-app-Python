-- Uitvoeren in Supabase -> SQL Editor (dezelfde database als de Productieplanning).
-- Mag vaker uitgevoerd worden: er gaan geen gegevens verloren en er wordt niets gewist.
-- Eerst sql/2026-12-plattegrond-plaatsen.sql sql/2026-12-plekken-historie.sql
-- en sql/2026-12-uitbesteding.sql (moeten al gedaan zijn).
--
-- Na het gereedmelden van een bewerking zet de app de bakken op de parkeerplaats van de volgende bewerking.
--
-- Toegang, afgesproken met de gebruiker:
--   automatisch plaatsen: iedereen die ingelogd is en een order gereedmeldt
--     (alleen vlak na een gereedmelding van die order, en alleen op de parkeerplaatsen voor vertanden,
--     wassen, gereed product, UB Harderij en Verzinken)
--   met de hand plaatsen / weghalen: verandert NIET
--     (siddiq.klein@degierdrivesystems.com en iedereen met het vinkje mag_plaatsen)

create or replace function zet_bak_na_gereed(p_locatie text, p_artikel text, p_po_nummer text, p_aantal integer)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_order text := trim(split_part(coalesce(p_po_nummer, ''), '/', 1));
begin
  if v_order = '' or coalesce(trim(p_artikel), '') = '' or p_aantal is null or p_aantal not between 1 and 99 then
    raise exception 'Order, artikel of aantal bakken klopt niet';
  end if;
  if p_locatie is null or p_locatie !~ '^(HALF-(0[1-9]|10)|(P200|GEREED|UBH|UBV)-[1-8]|WAS001-[1-6])$' then
    raise exception 'Geen parkeerplaats voor automatisch plaatsen';
  end if;
  if not exists (
    select 1 from afkeur_registraties a
     where a.gereed and a.aangemaakt_op > now() - interval '15 minutes'
       and trim(split_part(a.productieordernr, '/', 1)) = v_order
  ) then
    raise exception 'Deze order is niet net gereedgemeld';
  end if;

  -- Twee keer tikken of al met de hand geplaatst: niet dubbel neerzetten
  perform pg_advisory_xact_lock(hashtext('zet_bak_na_gereed'), hashtext(v_order));
  if exists (
    select 1 from verspaning_dragers d
     where d.weggehaald_op is null and trim(split_part(d.po_nummer, '/', 1)) = v_order
       and d.locatie ~ '^(HALF|P200|WAS001|GEREED|UBH|UBV)-'
  ) then
    return false;
  end if;

  insert into verspaning_dragers (locatie, soort, artikelnummer, po_nummer, aantal, geplaatst_door, bijgewerkt)
  values (p_locatie, 'bak', trim(p_artikel), trim(p_po_nummer), p_aantal,
          'automatisch na gereedmelden: ' || coalesce(auth.jwt() ->> 'email', ''), now());
  return true;
end;
$$;

revoke all on function zet_bak_na_gereed(text, text, text, integer) from public, anon;
grant execute on function zet_bak_na_gereed(text, text, text, integer) to authenticated;

-- Uitbesteding besteld (Besteld = J, bij de import uit Bemet) -> de bak van de parkeerplaats UB Harderij of
-- Verzinken af. De order staat dan op de kaart "Uitbesteed (nu weg)". Verder verandert er niets.
create or replace function ub_besteld_van_parkeerplaats()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  update verspaning_dragers
     set weggehaald_op = greatest(now(), bijgewerkt), weggehaald_door = 'automatisch: uitbesteding besteld'
   where weggehaald_op is null
     and locatie like case new.bewerking when 'Verzinken' then 'UBV-%' else 'UBH-%' end
     and trim(split_part(po_nummer, '/', 1)) = trim(split_part(new.productienummer, '/', 1));
  return new;
end;
$$;

drop trigger if exists ub_besteld_van_parkeerplaats on uitbesteding;
create trigger ub_besteld_van_parkeerplaats
  after insert or update on uitbesteding
  for each row
  when (new."open" and new.besteld_ja and new.bewerking in ('Harderij', 'Verzinken')
        and trim(split_part(new.productienummer, '/', 1)) <> '')
  execute function ub_besteld_van_parkeerplaats();

-- Controle:
-- select proname from pg_proc where proname = 'zet_bak_na_gereed';
