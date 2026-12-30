-- Bemet (report editor), rapport "Calc WerkVB": de export voor de assemblageplanning.
-- NIET in Supabase draaien. Leest alleen, verandert niets.
-- Gefilterd op productiedatum, niet op verkoopdatum: orders die in 2026 zijn verkocht voor 2027 gaan mee.
-- Geen einddatum: de app kiest zelf de jaren (dit jaar en volgend jaar) en schuift elk jaar mee.
-- Hoeft dus niet elk jaar aangepast te worden.
SELECT do_calc.do_stat, do_calc.do_ordnr,
       do_calc.do_matnr, do_calc.do_omsch,
       do_calc.do_prdtal, do_calc.do_prodfinish,
       do_calc.do_levtal, do_calc.do_pklever,
       do_calc.do_klant, do_calc.do_offnr,
       do_calc.do_prodnr, do_calc.do_lever,
       do_calc.do_sergr, do_calc.do_user1,
       do_calc.do_vink1, do_calc.do_vink2,
       do_calc.do_vink3, do_calc.do_vink4,
       do_calc.do_vink5
FROM do_calc do_calc
WHERE ( do_calc.do_stat > '5' )
       AND ( do_calc.do_prodfinish >= '2026-01-01' )
ORDER BY do_calc.do_matnr, do_calc.do_pklever,
         do_calc.do_prodfinish
