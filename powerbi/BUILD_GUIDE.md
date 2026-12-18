# Power BI build guide

Author: Chitrang

This package is generated and NOT verified. Power BI Desktop was not available when the files were written. Open `CreditDefault.pbip` in Power BI Desktop and save a `.pbix` yourself. No `.pbix` file is included.

The semantic model points at CSV files with absolute paths. If you move the folder, import the CSVs from `powerbi/csv` by hand.

## Relationships

- fact_clients[education_label] to dim_education[education_label]
- fact_clients[marriage_label] to dim_marriage[marriage_label]
- fact_clients[sex_label] to dim_sex[sex_label]
- fact_clients[limit_band] to dim_limit[limit_band]

dim_date holds April 2005 to September 2005. The client fact table is one row per client, so month slicers apply to the repayment history described in the build notes, not to a separate monthly fact.

## Measures

Paste the measures from `measures.dax`. Format rates as percentages.

## Executive Summary

- Cards: Clients, Defaults, Default Rate, Delay Rate Change
- Bar chart: dim_limit[limit_band] and Default Rate
- Bar chart: dim_education[education_label] and Default Rate
- Slicers: education, sex, limit band

## Deep Dive

- Matrix: education, marriage, Clients, Defaults, Default Rate, Limit Rank
- Column chart: September delay flag and Default Rate

## Details

- Table: client_id, age, sex_label, education_label, limit_bal, pay_0, bill_amt1, defaulted
- Slicers: marriage, limit band
