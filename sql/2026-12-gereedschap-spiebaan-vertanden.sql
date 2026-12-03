-- Gereedschap testen: rekenregels voor spiebaansteken en vertanden.
-- toerental       = ingaand toerental van de 2:1 houder (spiebaansteken)
-- vertand_product = Tandwiel / Worm / Wormwiel (bepaalt wat L is bij vertanden)
-- Eenmalig uitvoeren in Supabase (SQL Editor), VOORDAT de nieuwe versie live gaat,
-- anders mislukt het opslaan van een test.
alter table public.gereedschap_testen
    add column if not exists toerental numeric,
    add column if not exists vertand_product text;
