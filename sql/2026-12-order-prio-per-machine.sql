-- Prio per machine: Prio 1-2-3 geldt per bewerking (productieorder + bewerkingsplaats)
-- in plaats van per productieorder. Uitvoeren in Supabase -> SQL Editor, NA
-- sql/2026-12-order-prio.sql. Veilig om vaker uit te voeren; verwijdert geen gegevens.
--
-- Toegang (ongewijzigd, afgesproken):
--   - iedereen die ingelogd is: lezen
--   - prio aanpassen: alleen siddiq.klein@degierdrivesystems.com
--
-- Oude testregels (zonder bewerkingsplaats) blijven staan maar tellen niet meer mee.

alter table order_prio add column if not exists bewerkingsplaats text not null default '';

-- Sleutel wordt productieorder + bewerkingsplaats
alter table order_prio drop constraint if exists order_prio_pkey;
alter table order_prio add constraint order_prio_pkey primary key (productieordernr, bewerkingsplaats);

-- prio betekent nu: 0 = geen prio, 1-3 = vastgezette plek op de machine (check blijft 0-3)
