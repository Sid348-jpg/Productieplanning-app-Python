-- Gereedschap testen (frezen): aantal wisselplaten in de body, prijs van de
-- freesbody en levensduur van de freesbody in stuks. De snedebreedte per snede
-- staat in de bestaande kolom "snedes" (jsonb) en heeft geen kolom nodig.
-- Eenmalig uitvoeren in Supabase, VOORDAT de nieuwe versie live gaat, anders
-- mislukt het opslaan van een freestest. Mag vaker worden uitgevoerd.
alter table public.gereedschap_testen
    add column if not exists aantal_wisselplaten integer,
    add column if not exists prijs_freesbody numeric,
    add column if not exists levensduur_freesbody integer;
