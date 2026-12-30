# Eén Bemet-rapport voor de app

Het rapport `APP_EXPORT` zet alles wat de app nodig heeft in één bestand:
`C:\VSC\Data\APP_EXPORT.xlsx`. De app leest het met `utils/app_export.py`; hoe dat werkt staat in
[`Skills/import-app-export.md`](../../Skills/import-app-export.md) en de regels in
[`Rules/import-app-export.md`](../../Rules/import-app-export.md).

## Het rapport in Bemet

- Query: [app_export.sql](app_export.sql) (vijf onderdelen onder elkaar met `UNION ALL`; een
  subrapport komt niet mee in de export). Kies bij **Report > DataPipeline** deze query.
- Bestandstype: **Xlsx Gegevens Bestand** (Afdrukken > Export). Niet "XLS rapport bestand".
- Alleen velden met **Save** aan komen mee, van links naar rechts. Er is geen kopregel.
- Kolommen: `soort` en `k01` t/m `k07`, met in elke k-kolom drie velden gescheiden door `|`.
  Samen 21 velden, in de volgorde van de SELECT. Zo hoeft het rapport niet te veranderen als er
  velden bijkomen.
- Alles is tekst: datums als `jjjj-mm-dd`, getallen met een **punt**.
- Vóór het maken eerst in Bemet op **Verversen** drukken (weekbezetting).

## De onderdelen

| Soort | Tabel in Bemet | Filter in de query |
|---|---|---|
| ORDER | `do_order` (datum invoer uit `oi_inpro`) | artikel F, P of S; `S.` alleen status 8 |
| BEWERKING | `wb_weekbez` of `wb_weekbez2` (de nieuwste) | artikel `F.`, status 8, type I, uren > 0 |
| UREN | `ao_tijdr` | deze week en de twee vorige, hele weken |
| ARTIKEL | `lm_mat` | artikel `F.` (actief en vervallen) |
| INKOOP | `totinkoop` | kostensoort 3010, 3012, 3070; vanaf 1 januari vorig jaar of niet ontvangen |

- Kostensoort 3011 (koopdelen) zit er niet in.
- Potmeter: `do_vink1` = 500, `do_vink2` = 1000, `do_vink3` = 2000, `do_vink4` = 5000,
  `do_vink5` = 10000 Ohm. Tandwielset: `do_user1`.
- Afgeronde orders verdwijnen na een paar maanden uit `do_order`. De app bewaart ze zelf; het
  rapport moet daarom minstens elke maand draaien.

`veldnamen.sql` en `veldomschrijvingen.sql` zijn hulpquery's om velden in Bemet terug te vinden.

## Nog open

- Kan Bemet het rapport zelf op een vast tijdstip maken? De app leest de map rond 07:00.
- Na ongeveer een week oud en nieuw naast elkaar: overstappen (zie de skill).
