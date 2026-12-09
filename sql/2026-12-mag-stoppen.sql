-- Uitvoeren in Supabase -> SQL Editor. Mag vaker uitgevoerd worden; er gaan geen gegevens verloren.
-- Recht per gebruiker om orders te stoppen (voor het meetrapport: alleen op de tablet).
--   Bestaande gebruikers krijgen "ja" (zodat er niets verandert); nieuwe gebruikers standaard "nee".
-- Geen nieuwe policy nodig: de bestaande policies van gebruikers_toegang gelden ook voor deze kolom.

alter table gebruikers_toegang add column if not exists mag_stoppen boolean not null default true;
alter table gebruikers_toegang alter column mag_stoppen set default false;
