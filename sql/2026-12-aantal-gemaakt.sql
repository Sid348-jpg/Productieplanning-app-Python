-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Aantal gemaakte stuks dat de operator (niet verplicht) invult bij het stoppen van een order.
-- Geen nieuwe policy nodig: de bestaande policies van order_starts gelden ook voor deze kolom.

alter table order_starts add column if not exists aantal_gemaakt integer;
