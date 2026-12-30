SELECT CAST(d.s AS varchar(20)) AS soort,
       CAST(COALESCE(replace(left(f01, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f02, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f03, 80), '|', '/'), '') AS varchar(250)) AS k01,
       CAST(COALESCE(replace(left(f04, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f05, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f06, 80), '|', '/'), '') AS varchar(250)) AS k02,
       CAST(COALESCE(replace(left(f07, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f08, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f09, 80), '|', '/'), '') AS varchar(250)) AS k03,
       CAST(COALESCE(replace(left(f10, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f11, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f12, 80), '|', '/'), '') AS varchar(250)) AS k04,
       CAST(COALESCE(replace(left(f13, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f14, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f15, 80), '|', '/'), '') AS varchar(250)) AS k05,
       CAST(COALESCE(replace(left(f16, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f17, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f18, 80), '|', '/'), '') AS varchar(250)) AS k06,
       CAST(COALESCE(replace(left(f19, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f20, 80), '|', '/'), '') || '|' || COALESCE(replace(left(f21, 80), '|', '/'), '') AS varchar(250)) AS k07
FROM (
SELECT CAST('ORDER' AS text) AS s,
  CAST(o.do_prodnr AS text) AS f01, CAST(o.do_stat AS text) AS f02, CAST(o.do_offnr AS text) AS f03,
  CAST(o.do_klant AS text) AS f04, CAST(o.do_matnr AS text) AS f05, CAST(o.do_omsch AS text) AS f06,
  CAST(o.do_prdate AS text) AS f07, CAST(o.do_prodfinish AS text) AS f08, CAST(o.do_lever AS text) AS f09,
  CAST(o.do_sergr AS text) AS f10, CAST(o.do_besth AS text) AS f11, CAST(o.do_prdtal AS text) AS f12,
  CAST((SELECT min(p.oi_datin) FROM oi_inpro p WHERE CAST(p.oi_prodn AS text) = CAST(o.do_prodnr AS text)) AS text) AS f13, CAST(o.do_user1 AS text) AS f14, CAST(o.do_vink1 AS text) AS f15,
  CAST(o.do_vink2 AS text) AS f16, CAST(o.do_vink3 AS text) AS f17, CAST(o.do_vink4 AS text) AS f18,
  CAST(o.do_vink5 AS text) AS f19, CAST('' AS text) AS f20, CAST('' AS text) AS f21
FROM do_order o
WHERE COALESCE(CAST(o.do_prodnr AS text), '') <> ''
  AND substring(o.do_matnr from 1 for 1) IN ('F', 'P', 'S')
  AND (o.do_matnr NOT LIKE 'S.%' OR o.do_stat = '8')
UNION ALL
SELECT 'BEWERKING',
  CAST(w.wb_stat AS text), CAST(w.wb_offnr AS text), CAST(w.wb_klant AS text),
  CAST(w.wb_prodnr AS text), CAST(w.wb_matnr AS text), CAST(w.wb_omsch AS text),
  CAST(w.wb_start AS text), CAST(w.wb_lever AS text), CAST(w.wb_stdatnext AS text),
  CAST(w.wb_uren AS text), CAST(w.wb_sergr AS text), CAST(w.wb_bwpl AS text),
  CAST(w.wb_cyclustijd AS text), CAST(w.wb_door AS text), CAST(w.wb_insteltijd AS text),
  CAST(w.wb_week AS text), CAST(w.wb_bwstat AS text), CAST(w.wb_type AS text),
  CAST(w.wb_sysmodified AS text), '', ''
FROM wb_weekbez w
WHERE w.wb_matnr LIKE 'F.%' AND w.wb_stat = '8' AND w.wb_type = 'I'
  AND w.wb_uren > 0
  AND (SELECT COALESCE(max(wb_sysmodified), '1900-01-01') FROM wb_weekbez)
      >= (SELECT COALESCE(max(wb_sysmodified), '1900-01-01') FROM wb_weekbez2)
UNION ALL
SELECT 'BEWERKING',
  CAST(w.wb_stat AS text), CAST(w.wb_offnr AS text), CAST(w.wb_klant AS text),
  CAST(w.wb_prodnr AS text), CAST(w.wb_matnr AS text), CAST(w.wb_omsch AS text),
  CAST(w.wb_start AS text), CAST(w.wb_lever AS text), CAST(w.wb_stdatnext AS text),
  CAST(w.wb_uren AS text), CAST(w.wb_sergr AS text), CAST(w.wb_bwpl AS text),
  CAST(w.wb_cyclustijd AS text), CAST(w.wb_door AS text), CAST(w.wb_insteltijd AS text),
  CAST(w.wb_week AS text), CAST(w.wb_bwstat AS text), CAST(w.wb_type AS text),
  CAST(w.wb_sysmodified AS text), '', ''
FROM wb_weekbez2 w
WHERE w.wb_matnr LIKE 'F.%' AND w.wb_stat = '8' AND w.wb_type = 'I'
  AND w.wb_uren > 0
  AND (SELECT COALESCE(max(wb_sysmodified), '1900-01-01') FROM wb_weekbez2)
      > (SELECT COALESCE(max(wb_sysmodified), '1900-01-01') FROM wb_weekbez)
UNION ALL
SELECT 'UREN',
  CAST(u.ao_mannr AS text), CAST(u.ao_naam AS text), CAST(u.ao_bwpl AS text),
  CAST(u.ao_week AS text), CAST(u.ao_datum AS text), CAST(u.ao_gewtd AS text),
  CAST(u.ao_ordnr AS text), '', '',
  '', '', '',
  '', '', '',
  '', '', '',
  '', '', ''
FROM ao_tijdr u
WHERE CAST(u.ao_datum AS date) >= CAST(date_trunc('week', current_date) AS date) - 14
UNION ALL
SELECT 'ARTIKEL',
  CAST(m.lm_matn AS text), CAST(m.lm_omsch AS text), CAST(m.lm_hoev AS text),
  CAST(m.lm_resh AS text), CAST(m.lm_minh AS text), CAST(m.lm_preh AS text),
  CAST(m.lm_prehv AS text), CAST(m.lm_grpid AS text), '',
  '', '', '',
  '', '', '',
  '', '', '',
  '', '', ''
FROM lm_mat m
WHERE m.lm_matn LIKE 'F.%'
UNION ALL
SELECT 'INKOOP',
  CAST(i.in_bestel AS text), CAST(i.in_binnen AS text), CAST(i.in_kstsrt AS text),
  CAST(i.in_prodn AS text), CAST(i.in_nr AS text), CAST(i.in_matom AS text),
  CAST(i.in_besh AS text), CAST(i.in_datin AS text), CAST(i.in_bindat AS text),
  CAST(i.in_ontvh AS text), CAST(i.in_ontdat AS text), CAST(i.in_lvnaam AS text),
  '', '', '',
  '', '', '',
  '', '', ''
FROM totinkoop i
WHERE COALESCE(CAST(i.in_prodn AS text), '') <> ''
  AND CAST(i.in_kstsrt AS text) IN ('3010', '3012', '3070')
  AND (CAST(i.in_datin AS date) >= CAST(date_trunc('year', current_date) - interval '1 year' AS date)
       OR lower(COALESCE(CAST(i.in_binnen AS text), 'n')) NOT IN ('j', 'true', 't', '1'))
) d
