-- Wekelijks onderhoud: niveau hydrauliekolie (schuifbalk 0-100%) in plaats van een foto.
-- Uitvoeren in Supabase -> SQL Editor. Veilig om vaker uit te voeren; verwijdert geen gegevens.
-- Toegang verandert niet (zie sql/2026-12-wekelijks-onderhoud.sql).

alter table onderhoud_controles add column if not exists hydrauliek_procent numeric;
