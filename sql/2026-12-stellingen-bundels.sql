-- Plattegrond verspaning: bundels materiaal in de stellingen.
-- Voegt aan de gedeelde tabel logistiek_bakken (logistiek-app) de bundelgegevens toe.
-- Bestaande gegevens blijven staan; de logistiek-app merkt er niets van.
alter table public.logistiek_bakken
  add column if not exists materiaalsoort text,
  add column if not exists diameter numeric,   -- mm
  add column if not exists lengte numeric;     -- mm (bv. 3000 of 6000)
