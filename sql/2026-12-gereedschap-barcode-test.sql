-- Uitvoeren in Supabase -> SQL Editor.
-- Mag vaker uitgevoerd worden; er gaat niets weg.
--
-- Barcode van het doosje bij een gereedschapstest: wordt bij 'Test opslaan' bewaard.
-- Scant iemand later dezelfde barcode, dan vult de app de gegevens van die test in.
-- Rechten: dezelfde als de rest van gereedschap_testen (geen nieuwe regels nodig).
alter table gereedschap_testen add column if not exists barcode text;
create index if not exists gereedschap_testen_barcode on gereedschap_testen (barcode);
