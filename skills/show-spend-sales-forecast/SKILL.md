---
name: show-spend-sales-forecast
description: Reconcile daily ticketing sales with paid media spend and produce the one page forecast with recommended and planned spend and capacity hit dates, for live show reporting.
---

# Show spend and sales forecast

## Pull and verify the exports

- Download the data for the run instead of waiting for exports to appear. Pull paid media at campaign level by day and ticketing sales and financial reports for the full season, the last full day and any part day being reported.

- Cover at least the trailing three full days in every media pull. Platform figures restate after day close, so replace the earlier rows for those days and replace a part day row with the full day once it closes.

- Record the export period for each source with the filed export. A figure without its period cannot be reconciled against the tracker later.

- Check each single day export against the full period export before using it. A single day file that is hash identical to the full period file is a period selection that reset, not a day with season sized sales.

- Re-select the day inside the download step and export again when that duplicate appears. The Flicket download modal has been seen to reset to the full period, so verify the period inside the new file rather than trusting the clicks.

- Leave the affected figure blank and flagged when a true single day export cannot be obtained. Never invent a split of a full period total across days.

- Label any source that is stale with the last date it covers. A stale export is a coverage gap in the report, not a zero.

## Reconcile before forecasting

- Pair each source account with its destination binder or tracker before writing anything. Check the pairing again after filing and sweep for files left in the wrong binder, since a swapped source list files cleanly into the wrong home.

- Keep the scope of every total explicit. A partial season or single market export never overwrites a production wide season total, and comp or promo heavy days are flagged rather than read as paid demand.

- Reconcile tickets, face value, spend, cost per ticket and net by production and market for the last full day and the season. Note any figure that moved since the previous draft because part day sales landed, so a restatement is not read as an error.

- Name the box office channels and markets the tracker does not cover. Missing revenue and missing spend for the same market distort net in opposite directions, and both belong in the report as a gap.

- Flag export metadata that conflicts with the tracker, such as venue, date or event status, as a discrepancy with both values shown. The export alone does not establish which side is wrong.

## Check zero spend against the plan

- Diagnose zero or near zero spend in the ad account itself before reporting it as unexplained non delivery. Read campaign and ad set status, schedule end dates, delivery errors and last spend date for each campaign behind the planned rate.

- Treat a paused, ended or erroring campaign as the finding, with the dates it stopped and ends. Put that caveat beside any forecast hit dates whose plan rate assumes spend from campaigns that are not running.

- Compare budget with actual delivery before promising a restart will spend the plan. A campaign that spent a small fraction of its daily budget before pausing may deliver well under the planned rate when switched back on.

- Leave switching campaigns on or off to the user in a reporting run. Report the cause, the end date and the delivery history, then offer the restart as their decision.

## Check a surprising net

- Treat a very low net as a question, not a verdict. Check campaign matching, tracker formulas and channel coverage before calling it a data error or reporting it as real.

- Separate launch period spend from current pace. Heavy spend at on sale depresses season net long after daily cost per ticket has settled.

- Show the allocation behind shared campaigns. When a shared campaign is split across productions, state the share assigned to this production and the net on dedicated campaigns only, so the user can judge the allocation choice itself.

- Report the drivers with the corrected picture. Season spend against season gross, net per ticket and the named gaps tell the user whether to change spend, change allocation or fix data.

## Build the daily forecast

- Keep the daily forecast to one A4 page with four sections in this order. Past 7 days, Daily recommended, Recommended next 7 days and Our plan next 7 days.

- Keep it simple without going sparse. Past 7 days carries tickets, gross, spend, cost per ticket and net for each active production, and the daily recommended section carries a per day rate for each one, not only a weekly total.

- Show active productions in the main view only. Move closed shows to a separate Closed Shows tab in the tracker and leave them out of the daily page.

- Add capacity hit dates to both forward sections. Divide the tickets remaining to 75 percent and to 100 percent of capacity by the daily ticket rate each section implies, and give the resulting date for each production with the rate used.

- Say plainly when a rate does not reach 75 percent before the season closes or the show date passes. A hit date after close is a miss at that rate, and presenting it as a date alone hides the decision.

- Lock an agreed format into the standing daily job in the same pass. A format agreed in conversation and left out of the job definition will drift back on the next scheduled run.

## File and report

- File the exports, tracker updates, snapshots and forecast PDFs into each binder and verify register parity after filing. Archive superseded forecast versions as superseded rather than leaving two current looking PDFs.

- Report the last full day and the season by production and market, the daily recommended rates, what each forward rate hits and by when, and every exception still open. Keep exceptions such as stale sources, uncovered markets and campaigns not delivering against the plan in the report until they close.

## Available connectors

- [Meta Business Manager](/opt/hatch/connectors/meta_ads/CONNECTOR.md) for campaign level daily ad spend by account.

- [Google Sheets](/opt/hatch/connectors/google_sheets/CONNECTOR.md) for the spend and sales trackers and their formulas.

- [Google Drive](/opt/hatch/connectors/google_drive/CONNECTOR.md) for binder exports, snapshots and filed forecast PDFs.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Run the ticketing admin export through `browser.browse` when no connector covers it, carrying the exact productions, markets, report types and periods to download and the duplicate check to apply to each single day file.
