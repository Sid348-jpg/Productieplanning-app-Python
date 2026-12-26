-- Uitvoeren in het Supabase-project Productieplanning -> SQL Editor (NIET in het project klantenapp).
-- Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Vinkje "Mag klanten uitnodigen" (pagina Gebruikers), standaard uit.
--
-- Toegang: ongewijzigd. Alleen siddiq.klein@degierdrivesystems.com (beheerder) kan het vinkje zetten;
-- iedere gebruiker leest alleen de eigen regel (sql/2026-12-gebruikers-toegang.sql).
alter table gebruikers_toegang add column if not exists mag_klanten boolean not null default false;
