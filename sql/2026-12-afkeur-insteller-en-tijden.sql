-- Extra kolommen voor de productieplanning-app.
-- Uitvoeren in Supabase: SQL Editor -> New query -> plakken -> Run.
-- Veilig om vaker uit te voeren ("if not exists"); bestaande gegevens blijven staan.

-- 1. Afkeurvenster: wie heeft de machine ingesteld (insteller)
alter table afkeur_registraties
  add column if not exists insteller text;

-- 2. Scherm Tijden (branch gereed-keuze-en-tijden): geplande tijden uit de
--    weekbezetting, bewaard bij het opslaan van de afkeur
alter table afkeur_registraties
  add column if not exists geplande_insteltijd_min numeric,
  add column if not exists geplande_cyclustijd_sec numeric;

-- 3. Gereedmelding verwijderen met "Terug naar Gepland"
--    (branch gereed-keuze-en-tijden)
alter table order_starts
  add column if not exists buiten_status boolean not null default false;

-- Controle: deze query moet 4 regels tonen
select table_name, column_name, data_type
from information_schema.columns
where (table_name = 'afkeur_registraties'
       and column_name in ('insteller', 'geplande_insteltijd_min', 'geplande_cyclustijd_sec'))
   or (table_name = 'order_starts' and column_name = 'buiten_status')
order by table_name, column_name;
