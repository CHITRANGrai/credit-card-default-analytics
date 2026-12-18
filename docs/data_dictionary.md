# Data dictionary

Rows: 30,000
Date range: repayment, bill and payment fields cover April 2005 to September 2005. The default flag is the following month. The file has no client-level calendar date.
Missing values: the source file has no blank cells. Undocumented category codes are kept.

| Column | Type | Meaning | Blank cells |
|---|---|---|---:|
| client_id | integer | Client identifier from the source file. | 0 |
| limit_bal | integer | Credit limit in NT dollars. | 0 |
| sex | integer | Source code. 1 male, 2 female. | 0 |
| education | integer | Source code. 1 graduate school, 2 university, 3 high school, 4 others. 0, 5 and 6 are undocumented and kept. | 0 |
| marriage | integer | Source code. 1 married, 2 single, 3 others. 0 is undocumented and kept. | 0 |
| age | integer | Age in years. | 0 |
| pay_0 | integer | September 2005 repayment status. -1 paid duly, 1 or more is months of delay. | 0 |
| pay_2 | integer | August 2005 repayment status. | 0 |
| pay_3 | integer | July 2005 repayment status. | 0 |
| pay_4 | integer | June 2005 repayment status. | 0 |
| pay_5 | integer | May 2005 repayment status. | 0 |
| pay_6 | integer | April 2005 repayment status. | 0 |
| bill_amt1 | integer | September 2005 bill amount. | 0 |
| bill_amt2 | integer | August 2005 bill amount. | 0 |
| bill_amt3 | integer | July 2005 bill amount. | 0 |
| bill_amt4 | integer | June 2005 bill amount. | 0 |
| bill_amt5 | integer | May 2005 bill amount. | 0 |
| bill_amt6 | integer | April 2005 bill amount. | 0 |
| pay_amt1 | integer | September 2005 payment amount. | 0 |
| pay_amt2 | integer | August 2005 payment amount. | 0 |
| pay_amt3 | integer | July 2005 payment amount. | 0 |
| pay_amt4 | integer | June 2005 payment amount. | 0 |
| pay_amt5 | integer | May 2005 payment amount. | 0 |
| pay_amt6 | integer | April 2005 payment amount. | 0 |
| defaulted | integer | 1 if the client defaulted the next month, otherwise 0. | 0 |
| sex_label | text | Sex label mapped from the source code. | 0 |
| education_label | text | Education label. Undocumented codes are grouped as undocumented. | 0 |
| marriage_label | text | Marriage label. Undocumented codes are grouped as undocumented. | 0 |
| limit_band | text | Credit limit band used for reporting. | 0 |
| sep_delayed | integer | 1 if September repayment status is 1 or more. | 0 |
| aug_delayed | integer | 1 if August repayment status is 1 or more. | 0 |
| utilisation_sep | number | September bill divided by credit limit. | 0 |

Source columns before cleaning: 25.
