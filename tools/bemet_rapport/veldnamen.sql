SELECT CAST('KOLOM' AS varchar(20)) AS soort,
       CAST(t.table_name AS varchar(100)) AS k01,
       CAST(substring(t.velden from 1 for 250) AS varchar(250)) AS k02,
       CAST(substring(t.velden from 251 for 250) AS varchar(250)) AS k03,
       CAST(substring(t.velden from 501 for 250) AS varchar(250)) AS k04,
       CAST(substring(t.velden from 751 for 250) AS varchar(250)) AS k05,
       CAST(substring(t.velden from 1001 for 250) AS varchar(250)) AS k06,
       CAST(substring(t.velden from 1251 for 250) AS varchar(250)) AS k07
FROM (SELECT c.table_schema, c.table_name,
             (CAST(c.ordinal_position AS integer) - 1) / 60 AS deel,
             string_agg(CAST(c.column_name AS text), ',' ORDER BY c.ordinal_position) AS velden
      FROM information_schema.columns c
      WHERE c.table_schema NOT IN ('pg_catalog', 'information_schema')
      GROUP BY c.table_schema, c.table_name, (CAST(c.ordinal_position AS integer) - 1) / 60) t
ORDER BY t.table_name, t.deel
