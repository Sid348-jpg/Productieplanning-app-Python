-- Wassen: meerdere orders tegelijk op WAS001 en WAS002, net als bij Frezen.
--
-- De unieke index een_order_per_machine staat één lopende order per machine toe.
-- WAS001 en WAS002 komen bij de uitzonderingen (de freesmachines stonden er al in).
-- Er verandert niets aan de gegevens. Het bestand kan vaker gedraaid worden.

begin;

drop index if exists public.een_order_per_machine;
create unique index een_order_per_machine on public.order_starts (machine)
    where gestopt_op is null
      and machine <> all (array['FR001', 'FR002', 'FR003', 'FR004', 'FR005', 'FR006', 'FR007', 'FR008',
                                'WAS001', 'WAS002']);

commit;

-- Controle: in de uitkomst moeten WAS001 en WAS002 staan
select indexdef from pg_indexes where indexname = 'een_order_per_machine';
