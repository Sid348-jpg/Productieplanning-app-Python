-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Aantal gemaakte producten bij het stoppen van een order die nog niet gereed is
-- (Stop -> "Is de order gereed?" -> Nee). Per run: de stuks die bij die stop zijn gemaakt.
-- Geen nieuwe policy nodig: de bestaande policies van order_starts gelden ook voor deze kolom.

alter table order_starts add column if not exists aantal_gemaakt integer;
