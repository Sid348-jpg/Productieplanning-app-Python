# Skills

Each skill describes one feature of the app: goal, users, how it works,
input, output, technical details, files and test status.
The rules of each skill are in a separate file with the same name in
[`../Rules`](../Rules/README.md). General working rules are in
[`../Basic-Rules`](../Basic-Rules/README.md).

Skills are always written in English. App labels (e.g. "Order Gereed")
and Bemet column names stay in Dutch, as they appear in the app.

## Planning and production

| Skill | What it is for | Rules |
|---|---|---|
| [Production planning with capacity](production-planning-with-capacity.md) | See in one overview which operations are planned per machine, in which week, how full the machines are and what the status of each operation is. | [rules](../Rules/production-planning-with-capacity.md) |
| [Delivery time calculation (Levertijd berekenen)](delivery-time-calculation.md) | Propose an achievable delivery date per new order from the free machine hours, with the date to order material and to start the first machine. | [rules](../Rules/delivery-time-calculation.md) |
| [Assembly planning](assembly-planning.md) | See per week which orders still have to be assembled (from the Bemet export). | [rules](../Rules/assembly-planning.md) |
| [Order priority (Prio 1-3 per machine)](order-priority.md) | Per machine show the three most urgent operations (stock at or below minimum) as Prio 1, 2, 3; when Prio 1 is done the others move up; the administrator can put an operation on a place. | [rules](../Rules/order-priority.md) |
| [Start and stop orders](start-and-stop-orders.md) | Operators report in the app when they start and stop an operation, and on which machine. | [rules](../Rules/start-and-stop-orders.md) |
| [Edit and delete bookings](edit-and-delete-bookings.md) | The administrator fixes wrong start/stop bookings and completion reports from the planning window. | [rules](../Rules/edit-and-delete-bookings.md) |
| [Breakdowns and maintenance](breakdowns-and-maintenance.md) | Record when a machine is down because of a breakdown (unplanned downtime) or maintenance (planned downtime). | [rules](../Rules/breakdowns-and-maintenance.md) |
| [Weekly maintenance](weekly-maintenance.md) | Weekly checklist per machine with a responsible person and status green/orange/red; orange and red send a push notification, red also creates a breakdown report. | [rules](../Rules/weekly-maintenance.md) |
| [Scrap registration](scrap-registration.md) | When an operation is reported complete, record how many good and scrapped parts were made, why there was scrap, who did the first-article inspection, and store the measurement reports. | [rules](../Rules/scrap-registration.md) |
| [Tool testing (Gereedschap testen)](tool-testing.md) | Record tests of cutting tools from different suppliers and compare them with the current tool (benchmark): tool life, machining time and cost per piece. | [rules](../Rules/tool-testing.md) |
| [Tool catalogue](tool-catalogue.md) | Supplier price lists (e.g. Guhring) imported as a tool catalogue; fills code, description, supplier and price in Gereedschap test; setup sheet per article and copying a benchmark. | [rules](../Rules/tool-catalogue.md) |
| [Tool costs per order](tool-costs-per-order.md) | Tool costs per order, calculated from the benchmark tests per article number (nothing is booked by operators); only for the agreed people. | [rules](../Rules/tool-costs-per-order.md) |
| [Pull to vertanden](pull-vertanden.md) | Operators of the vertanden machines see which orders have their material ready on the parking place (block "Klaar om te vertanden", pill "Materiaal ligt klaar") and get a push notification, to shorten the waiting time after Draaien. | [rules](../Rules/pull-vertanden.md) |
| [Dashboard - floor plan machining (Plattegrond verspaning)](floor-plan-machining.md) | Start page: the machining hall from above. Tap a machine for orders, breakdown or maintenance; tap a rack, bin or pallet place to place or remove bundles, bins and pallets. | [rules](../Rules/floor-plan-machining.md) |
| [TV view (TV-weergave)](tv-view.md) | The floor plan to look at on a TV, pc, tablet or phone; nothing can be changed. | [rules](../Rules/tv-view.md) |

## Overviews

| Skill | What it is for | Rules |
|---|---|---|
| [Dashboard (Kengetallen)](dashboard.md) | The key figures in tiles (page "Kengetallen"). | [rules](../Rules/dashboard.md) |
| [Follow orders](follow-orders.md) | A colleague ticks an order and gets their own push notification (phone or pc) when it starts, the delivery date changes or it is ready. | [rules](../Rules/follow-orders.md) |
| [Customer app (Klantenapp)](customer-orders.md) | Customers follow their own orders in a separate app, by invitation of sales only. | [rules](../Rules/customer-orders.md) |
| [Orders page](orders-page.md) | An overview of all open production orders, with how much is already complete, how much still has to be produced and what the status in the planning is. | [rules](../Rules/orders-page.md) |
| [Stock page with article window](stock-page-with-article-window.md) | Quickly look up the stock of an article and see whether it is in the planning. | [rules](../Rules/stock-page-with-article-window.md) |
| [Scrap overview](scrap-overview.md) | See how much scrap there is, what causes it and what it costs: per order, per machine (work center) and per machine group. | [rules](../Rules/scrap-overview.md) |

## Performance

| Skill | What it is for | Rules |
|---|---|---|
| [Utilization](utilization.md) | See what percentage of the capacity per machine was actually used (produced). | [rules](../Rules/utilization.md) |
| [PCE calculation](pce-calculation.md) | Calculate the process cycle efficiency (PCE) per production order: how much of the total lead time was actually spent working on the product, and how much time was spent waiting. | [rules](../Rules/pce-calculation.md) |
| [PCE check](pce-check.md) | Show which orders were not (fully) completed in the app. | [rules](../Rules/pce-check.md) |
| [Skipped steps](skipped-steps.md) | Make sure every step in machine groups G, H and I (Wassen, Afpersen, Brootsen) is started and stopped in the app: warning when starting, list for everyone and a push notification to the supervisors. | [rules](../Rules/skipped-steps.md) |
| [Time check](time-check.md) | Compare actual setup time and cycle time per article number with the planned times from Bemet, and signal (push + Dashboard) when Bemet must be changed. | [rules](../Rules/time-check.md) |

## Imports

| Skill | What it is for | Rules |
|---|---|---|
| [Import weekly load (WB_WEEKBEZ)](import-weekly-load-wb-weekbez.md) | Bring all planned operations per work center (machine) from Bemet into the app. | [rules](../Rules/import-weekly-load-wb-weekbez.md) |
| [Import production orders (OI_INPRO)](import-production-orders-oi-inpro.md) | Bring the open production orders from Bemet into the app. | [rules](../Rules/import-production-orders-oi-inpro.md) |
| [Import stock (LM_MAT)](import-stock-lm-mat.md) | Bring the current stock and prices of all articles from Bemet into the app. | [rules](../Rules/import-stock-lm-mat.md) |
| [Import obsolete articles (LM_MAT_VERVALLEN)](import-obsolete-articles-lm-mat-vervallen.md) | Know the cost price of obsolete articles, so old scrap can still be valued in euros. | [rules](../Rules/import-obsolete-articles-lm-mat-vervallen.md) |
| [Import produced hours (AO_TIJDR)](import-produced-hours-ao-tijdr.md) | Bring the actually worked hours per work center (machine) per week from Bemet into the app. | [rules](../Rules/import-produced-hours-ao-tijdr.md) |
| [Import order history (DO_ORDER)](import-order-history-do-order.md) | Also bring the old and closed production orders into the app. | [rules](../Rules/import-order-history-do-order.md) |
| [Import scrap history (Excel)](import-scrap-history-excel.md) | Bring the old scrap lists from Excel (one per machine group, whole year) into a separate table in the app. | [rules](../Rules/import-scrap-history-excel.md) |
| [Import everything from one report (APP_EXPORT)](import-app-export.md) | One Bemet report instead of the separate exports, first side by side in a trial mode. | [rules](../Rules/import-app-export.md) |
| [Outsourcing (harderij, verzinken)](outsourcing.md) | See which orders are at a supplier for hardening or galvanizing and when they come back; kept out of the material purchasing dates. | [rules](../Rules/outsourcing.md) |

## Finance (only for the agreed email addresses)

| Skill | What it is for | Rules |
|---|---|---|
| [Machine hourly rate](machine-hourly-rate.md) | Calculate the machine hourly rate and integral cost price per work center from machine costs, staff wages and overhead. | [rules](../Rules/machine-hourly-rate.md) |
| [Overhead costs](overhead-costs.md) | Add up all indirect costs per year (tab Overhead of the machine hourly rate), split over machine hours and material, and take the amount over into the machine hourly rate. | [rules](../Rules/overhead-costs.md) |
| [Stock value](stock-value.md) | See the value of the stock (stock × cost price), filtered by article group (F, P, S, M, ...). | [rules](../Rules/stock-value.md) |
| [Downtime costs](downtime-costs.md) | Show in euros what breakdowns and maintenance cost, per month, per work center and per report. | [rules](../Rules/downtime-costs.md) |

## Administration and technical

| Skill | What it is for | Rules |
|---|---|---|
| [Days off](days-off.md) | Record days on which no work is done (mandatory days off, public holidays, bridge days), so the app takes them into account when calculating with working time, especially in the PCE. | [rules](../Rules/days-off.md) |
| [Login and user roles](login-and-user-roles.md) | Only own employees can use the app. | [rules](../Rules/login-and-user-roles.md) |
| [Layout, phone/tablet and hosting online](layout-mobile-and-hosting.md) | The app looks like De Gier, works well on computer, phone and tablet, and is online so colleagues can open it anywhere. | [rules](../Rules/layout-mobile-and-hosting.md) |
| [App tile](app-tile.md) | Installing the app on Android, Windows or iPhone/iPad gives a tile with the De Gier logo instead of the Streamlit logo. | [rules](../Rules/app-tile.md) |
| [Push notifications (ntfy)](push-notifications.md) | Send a push notification to the ntfy app on the phone for skipped steps and weekly maintenance (instead of email); free, works on iPhone. | [rules](../Rules/push-notifications.md) |
