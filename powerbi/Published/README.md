# Credit portfolio risk | Power BI

Author: Chitrang

Open [Credit.pbix](Credit.pbix) in Power BI Desktop. The data snapshot is embedded. No refresh or sign-in is required to explore it locally.

Client snapshot   /   TWD limits   /   Delay = one or more months past due. September and August refer to 2005.

- **Executive Summary**: filter the four cards and two charts using the three dropdowns. Select a chart mark to cross-filter.
- **Deep Dive**: compare the distributions and use the segment table to inspect the underlying groups.
- **Details**: filter and sort individual records. Filters are local to each page.

## Validation

Saved with Power BI Desktop and reopened as a PBIX. Checked all three page views, the embedded model, and 12 DAX measures against independent aggregations of the analysis records, overall and in each of 4 dimension filters. Filter definitions, DAX queries and expected results are in [checks.json](checks.json). Displayed values can be rounded.

SHA-256: `365076398c2a2283ffe73d93dbc3d883b454a93b24a3c9cac34ce7c5a9634432`

## Measures and full-sample values

- **Default rate**: `AVERAGE(Activity[Default flag])` — 0.2212
- **Clients**: `COUNTROWS(Activity)` — 30,000
- **Defaults**: `SUM(Activity[Default flag])` — 6,636
- **Median limit TWD**: `MEDIAN(Activity[Limit TWD])` — 140,000
- **September delay rate**: `AVERAGE(Activity[September delay])` — 0.227267
- **August delay rate**: `AVERAGE(Activity[August delay])` — 0.147933
- **Total limits TWD**: `SUM(Activity[Limit TWD])` — 5,024,529,680
- **Average limit TWD**: `AVERAGE(Activity[Limit TWD])` — 167,484.322667
- **Median age**: `MEDIAN(Activity[Age])` — 34
- **September delinquencies**: `SUM(Activity[September delay])` — 6,818
- **August delinquencies**: `SUM(Activity[August delay])` — 4,438
- **Billed TWD**: `SUM(Activity[September bill])` — 1,536,699,927

## Editable project

The [Credit.pbip](Credit.pbip) here is the source for this report. The original scaffold one directory up is separate. The csv folder is a snapshot. To refresh on another computer, update the local File.Contents paths in Power Query or the source TMDL tables to that folder, then use Home → Refresh. Rebuilding the repository's original analysis does not overwrite this release.
