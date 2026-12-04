-- Overgeslagen stappen: de reden die de operator invult als hij een bewerking start
-- terwijl een stap in groep E (bijv. Wassen) daarvoor niet in de app is gestart.
-- Uitvoeren in Supabase: SQL Editor -> New query -> plakken -> Run.
-- Veilig om vaker uit te voeren ("if not exists"); bestaande gegevens blijven staan.
-- Geeft geen nieuwe toegang: de bestaande regels (Row Level Security) van
-- order_starts blijven gelden.

alter table order_starts
  add column if not exists overgeslagen_reden text;

-- Controle: deze query moet 1 regel tonen
select table_name, column_name, data_type
from information_schema.columns
where table_name = 'order_starts' and column_name = 'overgeslagen_reden';
