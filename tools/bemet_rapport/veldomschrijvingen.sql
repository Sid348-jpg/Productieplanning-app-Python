SELECT CAST('NAAM' AS varchar(20)) AS soort,
       CAST(v.tabelnaam AS varchar(100)) AS k01,
       CAST(v.veldnaam AS varchar(100)) AS k02,
       CAST(v.veldn_kort AS varchar(200)) AS k03,
       CAST(v.veldn_lang AS varchar(200)) AS k04,
       CAST(v.uf_field AS varchar(100)) AS k05,
       CAST('' AS varchar(200)) AS k06,
       CAST('' AS varchar(200)) AS k07
FROM veldnaam v
WHERE lower(substring(CAST(v.veldnaam AS text) from 1 for 3)) IN ('do_', 'oi_', 'wb_', 'ao_', 'aa_', 'in_', 'lm_')
UNION ALL SELECT 'TEL', 'do_order', CAST(count(*) AS varchar(100)), CAST(max(do_sysmodified) AS varchar(100)), '', '', '', '' FROM do_order
UNION ALL SELECT 'TEL', 'do_his', CAST(count(*) AS varchar(100)), CAST(max(do_sysmodified) AS varchar(100)), '', '', '', '' FROM do_his
UNION ALL SELECT 'TEL', 'oi_inpro', CAST(count(*) AS varchar(100)), CAST(max(oi_sysmodified) AS varchar(100)), '', '', '', '' FROM oi_inpro
UNION ALL SELECT 'TEL', 'wb_weekbez', CAST(count(*) AS varchar(100)), CAST(max(wb_sysmodified) AS varchar(100)), '', '', '', '' FROM wb_weekbez
UNION ALL SELECT 'TEL', 'ao_tijdr', CAST(count(*) AS varchar(100)), CAST(max(ao_sysmodified) AS varchar(100)), '', '', '', '' FROM ao_tijdr
UNION ALL SELECT 'TEL', 'aa_atr', CAST(count(*) AS varchar(100)), CAST(max(aa_sysmodified) AS varchar(100)), '', '', '', '' FROM aa_atr
UNION ALL SELECT 'TEL', 'inkoop', CAST(count(*) AS varchar(100)), CAST(max(in_sysmodified) AS varchar(100)), '', '', '', '' FROM inkoop
UNION ALL SELECT 'TEL', 'hinkoop', CAST(count(*) AS varchar(100)), CAST(max(in_sysmodified) AS varchar(100)), '', '', '', '' FROM hinkoop
UNION ALL SELECT 'TEL', 'totinkoop', CAST(count(*) AS varchar(100)), CAST(max(in_sysmodified) AS varchar(100)), '', '', '', '' FROM totinkoop
UNION ALL SELECT 'TEL', 'lm_mat', CAST(count(*) AS varchar(100)), CAST(max(lm_sysmodified) AS varchar(100)), '', '', '', '' FROM lm_mat
