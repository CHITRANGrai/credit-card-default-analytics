"""Clean the UCI credit card default file and write the portfolio artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW_XLS = ROOT / "data" / "raw" / "default of credit card clients.xls"
INK = "1B3A4B"
GOLD = "B45309"

SEX = {1: "male", 2: "female"}
EDUCATION = {1: "graduate school", 2: "university", 3: "high school", 4: "others", 0: "undocumented", 5: "undocumented", 6: "undocumented"}
MARRIAGE = {1: "married", 2: "single", 3: "others", 0: "undocumented"}


def limit_band(value: float) -> str:
    if value <= 50000:
        return "<=50k"
    if value <= 100000:
        return "50-100k"
    if value <= 200000:
        return "100-200k"
    if value <= 500000:
        return "200-500k"
    return "500k+"


def load_raw() -> pd.DataFrame:
    raw = pd.read_excel(RAW_XLS, header=1)
    raw = raw.rename(columns={"default payment next month": "default_next_month"})
    return raw


def load_clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [c.strip().lower() for c in df.columns]
    df = df.rename(columns={"id": "client_id", "default_next_month": "defaulted"})
    df["sex_label"] = df["sex"].map(SEX)
    df["education_label"] = df["education"].map(EDUCATION)
    df["marriage_label"] = df["marriage"].map(MARRIAGE)
    df["limit_band"] = df["limit_bal"].map(limit_band)
    df["sep_delayed"] = (df["pay_0"] >= 1).astype(int)
    df["aug_delayed"] = (df["pay_2"] >= 1).astype(int)
    df["utilisation_sep"] = (df["bill_amt1"] / df["limit_bal"]).replace([float("inf"), float("-inf")], pd.NA)
    return df


def rate(frame: pd.DataFrame) -> float:
    return float(frame["defaulted"].mean()) if len(frame) else 0.0


def grouped(df: pd.DataFrame, column: str) -> list[dict]:
    out = (
        df.groupby(column)
        .agg(clients=("client_id", "count"), defaults=("defaulted", "sum"), default_rate=("defaulted", "mean"))
        .reset_index()
        .sort_values("default_rate", ascending=False)
    )
    return out.to_dict(orient="records")


def build_insights(df: pd.DataFrame) -> dict:
    features_num = ["limit_bal", "age", "pay_0", "pay_2", "pay_3", "pay_4", "pay_5", "pay_6", "bill_amt1", "pay_amt1"]
    features_cat = ["sex_label", "education_label", "marriage_label"]
    x = df[features_num + features_cat]
    y = df["defaulted"]
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, random_state=42, stratify=y)
    model = Pipeline(
        [
            (
                "prep",
                ColumnTransformer(
                    [
                        ("num", StandardScaler(), features_num),
                        ("cat", OneHotEncoder(handle_unknown="ignore"), features_cat),
                    ]
                ),
            ),
            ("clf", LogisticRegression(max_iter=500, class_weight="balanced")),
        ]
    )
    model.fit(x_train, y_train)
    auc = float(roc_auc_score(y_test, model.predict_proba(x_test)[:, 1]))
    return {
        "rows": int(len(df)),
        "defaults": int(df["defaulted"].sum()),
        "default_rate": rate(df),
        "sep_delayed_clients": int(df["sep_delayed"].sum()),
        "sep_delayed_default_rate": rate(df[df["sep_delayed"] == 1]),
        "sep_current_default_rate": rate(df[df["sep_delayed"] == 0]),
        "aug_delayed_clients": int(df["aug_delayed"].sum()),
        "aug_delayed_default_rate": rate(df[df["aug_delayed"] == 1]),
        "sep_delay_share": float(df["sep_delayed"].mean()),
        "aug_delay_share": float(df["aug_delayed"].mean()),
        "low_limit_default_rate": rate(df[df["limit_band"] == "<=50k"]),
        "high_limit_default_rate": rate(df[df["limit_band"] == "500k+"]),
        "low_limit_clients": int((df["limit_band"] == "<=50k").sum()),
        "high_limit_clients": int((df["limit_band"] == "500k+").sum()),
        "graduate_default_rate": rate(df[df["education_label"] == "graduate school"]),
        "high_school_default_rate": rate(df[df["education_label"] == "high school"]),
        "male_default_rate": rate(df[df["sex_label"] == "male"]),
        "female_default_rate": rate(df[df["sex_label"] == "female"]),
        "median_limit": float(df["limit_bal"].median()),
        "median_age": float(df["age"].median()),
        "model_auc": auc,
        "model_holdout_rows": int(len(y_test)),
        "by_limit": grouped(df, "limit_band"),
        "by_education": grouped(df, "education_label"),
        "by_marriage": grouped(df, "marriage_label"),
        "by_sex": grouped(df, "sex_label"),
        "undocumented_education": int((df["education_label"] == "undocumented").sum()),
        "undocumented_marriage": int((df["marriage_label"] == "undocumented").sum()),
    }


def write_dictionary(raw: pd.DataFrame, df: pd.DataFrame) -> None:
    meanings = {
        "client_id": ("integer", "Client identifier from the source file."),
        "limit_bal": ("integer", "Credit limit in NT dollars."),
        "sex": ("integer", "Source code. 1 male, 2 female."),
        "education": ("integer", "Source code. 1 graduate school, 2 university, 3 high school, 4 others. 0, 5 and 6 are undocumented and kept."),
        "marriage": ("integer", "Source code. 1 married, 2 single, 3 others. 0 is undocumented and kept."),
        "age": ("integer", "Age in years."),
        "pay_0": ("integer", "September 2005 repayment status. -1 paid duly, 1 or more is months of delay."),
        "pay_2": ("integer", "August 2005 repayment status."),
        "pay_3": ("integer", "July 2005 repayment status."),
        "pay_4": ("integer", "June 2005 repayment status."),
        "pay_5": ("integer", "May 2005 repayment status."),
        "pay_6": ("integer", "April 2005 repayment status."),
        "bill_amt1": ("integer", "September 2005 bill amount."),
        "bill_amt2": ("integer", "August 2005 bill amount."),
        "bill_amt3": ("integer", "July 2005 bill amount."),
        "bill_amt4": ("integer", "June 2005 bill amount."),
        "bill_amt5": ("integer", "May 2005 bill amount."),
        "bill_amt6": ("integer", "April 2005 bill amount."),
        "pay_amt1": ("integer", "September 2005 payment amount."),
        "pay_amt2": ("integer", "August 2005 payment amount."),
        "pay_amt3": ("integer", "July 2005 payment amount."),
        "pay_amt4": ("integer", "June 2005 payment amount."),
        "pay_amt5": ("integer", "May 2005 payment amount."),
        "pay_amt6": ("integer", "April 2005 payment amount."),
        "defaulted": ("integer", "1 if the client defaulted the next month, otherwise 0."),
        "sex_label": ("text", "Sex label mapped from the source code."),
        "education_label": ("text", "Education label. Undocumented codes are grouped as undocumented."),
        "marriage_label": ("text", "Marriage label. Undocumented codes are grouped as undocumented."),
        "limit_band": ("text", "Credit limit band used for reporting."),
        "sep_delayed": ("integer", "1 if September repayment status is 1 or more."),
        "aug_delayed": ("integer", "1 if August repayment status is 1 or more."),
        "utilisation_sep": ("number", "September bill divided by credit limit."),
    }
    lines = [
        "# Data dictionary",
        "",
        f"Rows: {len(df):,}",
        "Date range: repayment, bill and payment fields cover April 2005 to September 2005. The default flag is the following month. The file has no client-level calendar date.",
        "Missing values: the source file has no blank cells. Undocumented category codes are kept.",
        "",
        "| Column | Type | Meaning | Blank cells |",
        "|---|---|---|---:|",
    ]
    for col in df.columns:
        kind, meaning = meanings[col]
        lines.append(f"| {col} | {kind} | {meaning} | {int(df[col].isna().sum())} |")
    lines.append("")
    lines.append(f"Source columns before cleaning: {raw.shape[1]}.")
    (ROOT / "docs" / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def style_header(ws, cols, fill):
    for col in range(1, cols + 1):
        cell = ws.cell(1, col)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.alignment = Alignment(vertical="center")


def write_excel(raw: pd.DataFrame, df: pd.DataFrame) -> None:
    wb = Workbook()
    wb.properties.creator = "Chitrang"
    wb.properties.lastModifiedBy = "Chitrang"
    wb.properties.title = "Credit card default analytics"
    wb.properties.subject = "Prepared by Chitrang"

    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = "Credit card default risk"
    cover["A1"].font = Font(name="Calibri", size=22, bold=True, color=INK)
    cover["A3"] = "Author: Chitrang"
    cover["A4"] = "Use the Dashboard sheet. Education, limit band and sex dropdowns filter the KPI formulas."
    cover["A5"] = "Pivot tables and slicers are not created by this workbook. Add them in Excel if you want them."
    cover["A7"] = "Raw Data holds the source columns as an Excel table."
    cover["A8"] = "Cleaned Data adds labels, limit band and delay flags."
    cover["A9"] = "Data Dictionary lists every cleaned column."
    cover["A10"] = "Calculations holds the formulas used by the dashboard."
    cover.column_dimensions["A"].width = 92

    raw_ws = wb.create_sheet("Raw Data")
    for row in dataframe_to_rows(raw, index=False, header=True):
        raw_ws.append(row)
    style_header(raw_ws, raw.shape[1], INK)
    raw_ws.add_table(
        Table(
            displayName="RawClients",
            ref=f"A1:{get_column_letter(raw.shape[1])}{len(raw) + 1}",
            tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True),
        )
    )

    clean_cols = [
        "client_id", "limit_bal", "sex_label", "education_label", "marriage_label", "age",
        "pay_0", "pay_2", "bill_amt1", "bill_amt2", "pay_amt1", "defaulted", "limit_band",
        "sep_delayed", "aug_delayed",
    ]
    clean = df[clean_cols]
    clean_ws = wb.create_sheet("Cleaned Data")
    for row in dataframe_to_rows(clean.drop(columns=["sep_delayed", "aug_delayed"]), index=False, header=True):
        clean_ws.append(row)
    clean_ws.cell(1, 14, "sep_delayed")
    clean_ws.cell(1, 15, "aug_delayed")
    style_header(clean_ws, 15, GOLD)
    for i in range(2, len(clean) + 2):
        clean_ws.cell(i, 14, f"=IF(G{i}>=1,1,0)")
        clean_ws.cell(i, 15, f"=IF(H{i}>=1,1,0)")
    clean_ws.add_table(
        Table(
            displayName="CleanClients",
            ref=f"A1:O{len(clean) + 1}",
            tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True),
        )
    )

    dict_ws = wb.create_sheet("Data Dictionary")
    dict_ws.append(["Column", "Meaning"])
    style_header(dict_ws, 2, INK)
    for col in clean_cols:
        dict_ws.append([col, col.replace("_", " ")])
    dict_ws.column_dimensions["A"].width = 22
    dict_ws.column_dimensions["B"].width = 40

    lists = wb.create_sheet("Lists")
    educations = ["All"] + sorted(df["education_label"].unique())
    bands = ["All", "<=50k", "50-100k", "100-200k", "200-500k", "500k+"]
    sexes = ["All", "female", "male"]
    for i, value in enumerate(educations, start=2):
        lists.cell(i, 1, value)
    for i, value in enumerate(bands, start=2):
        lists.cell(i, 2, value)
    for i, value in enumerate(sexes, start=2):
        lists.cell(i, 3, value)
    lists.sheet_state = "hidden"

    calc = wb.create_sheet("Calculations")
    edu = 'IF(Dashboard!$B$2="All",CleanClients[education_label],Dashboard!$B$2)'
    band = 'IF(Dashboard!$B$3="All",CleanClients[limit_band],Dashboard!$B$3)'
    sex = 'IF(Dashboard!$B$4="All",CleanClients[sex_label],Dashboard!$B$4)'
    match = f"(CleanClients[education_label]={edu})*(CleanClients[limit_band]={band})*(CleanClients[sex_label]={sex})"
    calc["A5"] = "Clients"
    calc["B5"] = f"=SUMPRODUCT({match})"
    calc["A6"] = "Defaults"
    calc["B6"] = f"=SUMPRODUCT((CleanClients[defaulted])*{match})"
    calc["A7"] = "Default rate"
    calc["B7"] = "=IF(B5=0,NA(),B6/B5)"
    calc["A8"] = "September delay rate"
    calc["B8"] = f"=IF(B5=0,NA(),SUMPRODUCT((CleanClients[sep_delayed])*{match})/B5)"
    calc["A9"] = "August delay rate"
    calc["B9"] = f"=IF(B5=0,NA(),SUMPRODUCT((CleanClients[aug_delayed])*{match})/B5)"
    calc["B7"].number_format = "0.0%"
    calc["B8"].number_format = "0.0%"
    calc["B9"].number_format = "0.0%"
    calc["A11"] = "Limit band"
    calc["B11"] = "Clients"
    calc["C11"] = "Defaults"
    calc["D11"] = "Default rate"
    for i, label in enumerate(["<=50k", "50-100k", "100-200k", "200-500k", "500k+"], start=12):
        calc.cell(i, 1, label)
        calc.cell(i, 2, f'=SUMPRODUCT((CleanClients[limit_band]=A{i})*(CleanClients[education_label]=IF(Dashboard!$B$2="All",CleanClients[education_label],Dashboard!$B$2))*(CleanClients[sex_label]=IF(Dashboard!$B$4="All",CleanClients[sex_label],Dashboard!$B$4)))')
        calc.cell(i, 3, f'=SUMPRODUCT((CleanClients[defaulted])*(CleanClients[limit_band]=A{i})*(CleanClients[education_label]=IF(Dashboard!$B$2="All",CleanClients[education_label],Dashboard!$B$2))*(CleanClients[sex_label]=IF(Dashboard!$B$4="All",CleanClients[sex_label],Dashboard!$B$4)))')
        calc.cell(i, 4, f"=IF(B{i}=0,NA(),C{i}/B{i})")
        calc.cell(i, 4).number_format = "0.0%"

    dash = wb.create_sheet("Dashboard", 1)
    dash["A1"] = "Credit card default risk"
    dash["A1"].font = Font(name="Calibri", size=20, bold=True, color=INK)
    dash["A2"] = "Education"
    dash["B2"] = "All"
    dash["A3"] = "Limit band"
    dash["B3"] = "All"
    dash["A4"] = "Sex"
    dash["B4"] = "All"
    dash["A6"] = "Clients"
    dash["B6"] = "=Calculations!B5"
    dash["A7"] = "Defaults"
    dash["B7"] = "=Calculations!B6"
    dash["A8"] = "Default rate"
    dash["B8"] = "=Calculations!B7"
    dash["B8"].number_format = "0.0%"
    dash["A9"] = "September delay vs August"
    dash["B9"] = "=Calculations!B8-Calculations!B9"
    dash["B9"].number_format = "+0.0%;-0.0%;0.0%"
    for cell in ("A6", "A7", "A8", "A9"):
        dash[cell].font = Font(name="Calibri", bold=True, color=INK)
        dash[cell.replace("A", "B")].font = Font(name="Calibri", size=16, bold=True)
    edu_dv = DataValidation(type="list", formula1=f"=Lists!$A$2:$A${1 + len(educations)}", allow_blank=False)
    band_dv = DataValidation(type="list", formula1="=Lists!$B$2:$B$7", allow_blank=False)
    sex_dv = DataValidation(type="list", formula1="=Lists!$C$2:$C$4", allow_blank=False)
    dash.add_data_validation(edu_dv)
    dash.add_data_validation(band_dv)
    dash.add_data_validation(sex_dv)
    edu_dv.add(dash["B2"])
    band_dv.add(dash["B3"])
    sex_dv.add(dash["B4"])
    dash["A11"] = "Default rate by limit band"
    for i in range(5):
        dash.cell(12 + i, 1, f"=Calculations!A{12 + i}")
        dash.cell(12 + i, 2, f"=Calculations!D{12 + i}")
        dash.cell(12 + i, 2).number_format = "0.0%"
    chart = BarChart()
    chart.title = "Default rate by limit band"
    chart.y_axis.title = "Default rate"
    data = Reference(dash, min_col=2, min_row=11, max_row=16)
    cats = Reference(dash, min_col=1, min_row=12, max_row=16)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.style = 10
    dash.add_chart(chart, "D11")
    dash.conditional_formatting.add(
        "B12:B16",
        ColorScaleRule(start_type="min", start_color="E7EEF2", mid_type="percentile", mid_value=50, mid_color="F4E1C1", end_type="max", end_color="B45309"),
    )
    dash["A20"] = "Built by Chitrang"
    dash.column_dimensions["A"].width = 32
    dash.column_dimensions["B"].width = 18
    dash.sheet_view.showGridLines = False

    wb.save(ROOT / "excel" / "credit-card-default-analytics.xlsx")


def write_powerbi(df: pd.DataFrame) -> None:
    csv_dir = ROOT / "powerbi" / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    fact_cols = [
        "client_id", "limit_bal", "sex_label", "education_label", "marriage_label", "age",
        "pay_0", "pay_2", "bill_amt1", "bill_amt2", "pay_amt1", "defaulted", "limit_band",
        "sep_delayed", "aug_delayed",
    ]
    df[fact_cols].to_csv(csv_dir / "fact_clients.csv", index=False)
    for name, column, key in (
        ("dim_education", "education_label", "education_key"),
        ("dim_marriage", "marriage_label", "marriage_key"),
        ("dim_sex", "sex_label", "sex_key"),
        ("dim_limit", "limit_band", "limit_key"),
    ):
        dim = pd.DataFrame({column: sorted(df[column].unique())})
        dim.insert(0, key, range(1, len(dim) + 1))
        dim.to_csv(csv_dir / f"{name}.csv", index=False)
    months = pd.DataFrame(
        {
            "month_key": [200504, 200505, 200506, 200507, 200508, 200509],
            "month_label": ["Apr 2005", "May 2005", "Jun 2005", "Jul 2005", "Aug 2005", "Sep 2005"],
            "month_num": [4, 5, 6, 7, 8, 9],
            "year": [2005] * 6,
        }
    )
    months.to_csv(csv_dir / "dim_date.csv", index=False)

    measures = """# Credit default measures
# Author: Chitrang

Clients = COUNTROWS ( fact_clients )
Defaults = SUM ( fact_clients[defaulted] )
Default Rate = DIVIDE ( [Defaults], [Clients] )
September Delayed = SUM ( fact_clients[sep_delayed] )
August Delayed = SUM ( fact_clients[aug_delayed] )
September Delay Rate = DIVIDE ( [September Delayed], [Clients] )
August Delay Rate = DIVIDE ( [August Delayed], [Clients] )
Delay Rate Change = [September Delay Rate] - [August Delay Rate]
Average Limit = AVERAGE ( fact_clients[limit_bal] )
Average September Bill = AVERAGE ( fact_clients[bill_amt1] )
Average August Bill = AVERAGE ( fact_clients[bill_amt2] )
Bill Change = [Average September Bill] - [Average August Bill]
Share of Defaults = DIVIDE ( [Defaults], CALCULATE ( [Defaults], ALLSELECTED ( fact_clients ) ) )
Limit Rank = RANKX ( ALLSELECTED ( dim_limit ), [Default Rate], , DESC, DENSE )
Running Defaults = CALCULATE ( [Defaults], FILTER ( ALLSELECTED ( dim_limit ), dim_limit[limit_key] <= MAX ( dim_limit[limit_key] ) ) )
Delayed Default Rate = CALCULATE ( [Default Rate], fact_clients[sep_delayed] = 1 )
Current Default Rate = CALCULATE ( [Default Rate], fact_clients[sep_delayed] = 0 )
"""
    (ROOT / "powerbi" / "measures.dax").write_text(measures, encoding="utf-8")
    theme = {
        "name": "Chitrang Credit",
        "dataColors": ["#1B3A4B", "#B45309", "#0F6E56", "#1D4E89", "#7C3AED", "#BE123C"],
        "background": "#F6F4F1",
        "foreground": "#1B3A4B",
        "tableAccent": "#1B3A4B",
    }
    (ROOT / "powerbi" / "theme.json").write_text(json.dumps(theme, indent=2), encoding="utf-8")

    (ROOT / "powerbi" / "CreditDefault.pbip").write_text(
        json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "CreditDefault.Report"}}], "settings": {}}, indent=2),
        encoding="utf-8",
    )
    report = ROOT / "powerbi" / "CreditDefault.Report"
    model = ROOT / "powerbi" / "CreditDefault.SemanticModel"
    (report / "definition" / "pages").mkdir(parents=True, exist_ok=True)
    (model / "definition" / "tables").mkdir(parents=True, exist_ok=True)
    (report / "definition.pbir").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                "version": "4.0",
                "datasetReference": {"byPath": {"path": "../CreditDefault.SemanticModel"}},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (model / "definition.pbism").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "4.0",
                "settings": {},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (model / "definition" / "database.tmdl").write_text(
        "database\n\tcompatibilityLevel: 1567\n\n\tmodel Model\n\t\tculture: en-US\n\t\tdefaultPowerBIDataSourceVersion: powerBI_V3\n",
        encoding="utf-8",
    )
    (model / "definition" / "model.tmdl").write_text(
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\nref table fact_clients\nref table dim_education\nref table dim_marriage\nref table dim_sex\nref table dim_limit\nref table dim_date\n",
        encoding="utf-8",
    )

    def table_tmdl(name: str, columns: list[tuple[str, str]], csv_name: str) -> str:
        lines = [f"table {name}", ""]
        for col, dtype in columns:
            lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {col}", ""]
        path = str(csv_dir / csv_name).replace("\\", "\\\\")
        lines += [
            f"\tpartition {name} = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\tlet",
            f'\t\t\t\tSource = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])",
            "\t\t\tin",
            "\t\t\t\tPromoted",
            "",
        ]
        return "\n".join(lines)

    (model / "definition" / "tables" / "fact_clients.tmdl").write_text(
        table_tmdl(
            "fact_clients",
            [
                ("client_id", "int64"), ("limit_bal", "int64"), ("sex_label", "string"),
                ("education_label", "string"), ("marriage_label", "string"), ("age", "int64"),
                ("pay_0", "int64"), ("pay_2", "int64"), ("bill_amt1", "int64"), ("bill_amt2", "int64"),
                ("pay_amt1", "int64"), ("defaulted", "int64"), ("limit_band", "string"),
                ("sep_delayed", "int64"), ("aug_delayed", "int64"),
            ],
            "fact_clients.csv",
        )
        + "\n\tmeasure Clients = COUNTROWS(fact_clients)\n\tmeasure Defaults = SUM(fact_clients[defaulted])\n\tmeasure 'Default Rate' = DIVIDE([Defaults], [Clients])\n",
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "dim_education.tmdl").write_text(
        table_tmdl("dim_education", [("education_key", "int64"), ("education_label", "string")], "dim_education.csv"), encoding="utf-8"
    )
    (model / "definition" / "tables" / "dim_marriage.tmdl").write_text(
        table_tmdl("dim_marriage", [("marriage_key", "int64"), ("marriage_label", "string")], "dim_marriage.csv"), encoding="utf-8"
    )
    (model / "definition" / "tables" / "dim_sex.tmdl").write_text(
        table_tmdl("dim_sex", [("sex_key", "int64"), ("sex_label", "string")], "dim_sex.csv"), encoding="utf-8"
    )
    (model / "definition" / "tables" / "dim_limit.tmdl").write_text(
        table_tmdl("dim_limit", [("limit_key", "int64"), ("limit_band", "string")], "dim_limit.csv"), encoding="utf-8"
    )
    (model / "definition" / "tables" / "dim_date.tmdl").write_text(
        table_tmdl("dim_date", [("month_key", "int64"), ("month_label", "string"), ("month_num", "int64"), ("year", "int64")], "dim_date.csv"),
        encoding="utf-8",
    )
    (model / "definition" / "relationships.tmdl").write_text(
        "\n".join(
            [
                "relationship education",
                "\tfromColumn: fact_clients.education_label",
                "\ttoColumn: dim_education.education_label",
                "",
                "relationship marriage",
                "\tfromColumn: fact_clients.marriage_label",
                "\ttoColumn: dim_marriage.marriage_label",
                "",
                "relationship sex",
                "\tfromColumn: fact_clients.sex_label",
                "\ttoColumn: dim_sex.sex_label",
                "",
                "relationship limit",
                "\tfromColumn: fact_clients.limit_band",
                "\ttoColumn: dim_limit.limit_band",
                "",
            ]
        ),
        encoding="utf-8",
    )
    pages = report / "definition" / "pages"
    (pages / "pages.json").write_text(json.dumps({"pageOrder": ["executive", "deepdive", "details"], "activePageName": "executive"}, indent=2), encoding="utf-8")
    for name, display in (("executive", "Executive Summary"), ("deepdive", "Deep Dive"), ("details", "Details")):
        page_dir = pages / name
        page_dir.mkdir(exist_ok=True)
        (page_dir / "page.json").write_text(
            json.dumps(
                {
                    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json",
                    "name": name,
                    "displayName": display,
                    "displayOption": "FitToPage",
                    "height": 720,
                    "width": 1280,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    (report / "definition" / "version.json").write_text(json.dumps({"version": "2.0.0"}, indent=2), encoding="utf-8")
    (report / "definition" / "report.json").write_text(json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU10"}}}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "BUILD_GUIDE.md").write_text(
        """# Power BI build guide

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
""",
        encoding="utf-8",
    )


def write_dashboard_json(df: pd.DataFrame, insights: dict) -> None:
    keep = [
        "client_id", "limit_bal", "sex_label", "education_label", "marriage_label", "age",
        "pay_0", "pay_2", "bill_amt1", "bill_amt2", "defaulted", "limit_band", "sep_delayed", "aug_delayed",
    ]
    payload = {
        "rows": df[keep].to_dict(orient="records"),
        "insights": {
            "rows": insights["rows"],
            "defaults": insights["defaults"],
            "default_rate": insights["default_rate"],
            "sep_delayed_default_rate": insights["sep_delayed_default_rate"],
            "sep_current_default_rate": insights["sep_current_default_rate"],
            "low_limit_default_rate": insights["low_limit_default_rate"],
            "high_limit_default_rate": insights["high_limit_default_rate"],
            "graduate_default_rate": insights["graduate_default_rate"],
            "high_school_default_rate": insights["high_school_default_rate"],
            "model_auc": insights["model_auc"],
        },
    }
    (ROOT / "dashboard" / "data" / "clients.json").write_text(json.dumps(payload), encoding="utf-8")


def main() -> None:
    raw = load_raw()
    raw.to_csv(ROOT / "data" / "raw" / "credit_card_default.csv", index=False)
    df = load_clean(raw)
    df.to_csv(ROOT / "data" / "clean" / "credit_clients_clean.csv", index=False)
    insights = build_insights(df)
    (ROOT / "docs" / "insights.json").write_text(json.dumps(insights, indent=2), encoding="utf-8")
    write_dictionary(raw, df)
    write_excel(raw, df)
    write_powerbi(df)
    write_dashboard_json(df, insights)
    print("rows", len(df))
    print("default_rate", round(insights["default_rate"], 4))
    print("auc", round(insights["model_auc"], 4))
    print("sep_delayed", round(insights["sep_delayed_default_rate"], 4))
    print("low_limit", round(insights["low_limit_default_rate"], 4))


if __name__ == "__main__":
    main()
