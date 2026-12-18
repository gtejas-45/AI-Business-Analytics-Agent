"""
Smart Business & General KPI Engine for InsightForge AI.

Supports any unknown dataset by combining:
1. Expanded semantic role detection (sales/revenue, profit, cost, quantity, discount, price,
   salary, balance, transaction_amount, rating/score, order_id, customer_id, employee_id,
   date, status/churn, category).
2. Optional Groq AI semantic column understanding (`use_ai=True`) with automatic fallback
   to heuristic matching if Groq rate limits are exceeded or disabled.
3. Auto-selection of top-confidence semantic mappings when no manual mapping is provided,
   ensuring Business KPIs appear immediately while still honoring explicit user overrides.
4. Structured KPI Formatting metadata (`formatted_kpis`) with proper currency, percentage,
   integer count, and decimal formatting for crisp dashboard cards.
"""

import json
import re
from typing import Any

import numpy as np
import pandas as pd

from backend.agents.llm_client import invoke_llm_safe


# --------------------------------------------------
# STEP 1: VALIDATE INPUT DATA
# --------------------------------------------------

def validate_dataset(df: pd.DataFrame) -> None:
    """Validate that input is a non-empty DataFrame without duplicate column names."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")
    if df.empty:
        raise ValueError("Dataset is empty.")
    if len(df.columns) == 0:
        raise ValueError("Dataset has no columns.")
    if df.columns.duplicated().any():
        raise ValueError("Dataset contains duplicate column names.")


# --------------------------------------------------
# STEP 2: SUGGEST & AUTO-DETECT BUSINESS COLUMN MEANINGS
# --------------------------------------------------

def normalize_name(name: Any) -> str:
    """Normalize a column name to lowercase snake_case for matching."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


ALLOWED_SEMANTIC_ROLES = {
    "sales",
    "profit",
    "cost",
    "quantity",
    "discount",
    "price",
    "salary",
    "balance",
    "transaction_amount",
    "rating",
    "order_id",
    "customer_id",
    "employee_id",
    "date",
    "status",
    "category",
}


def suggest_semantic_columns(df: pd.DataFrame) -> dict[str, list[str]]:
    """
    Suggest possible business meanings using expanded column-name heuristics.
    Covers retail/ecommerce, finance/banking, HR/payroll, operations, and SaaS/subscription datasets.
    """
    aliases = {
        "sales": [
            "sales", "sale", "revenue", "total_revenue", "sales_amount",
            "turnover", "gmv", "gross_sales", "net_sales", "income", "total_price",
        ],
        "profit": [
            "profit", "net_profit", "gross_profit", "margin_amount", "earnings", "ebitda",
        ],
        "cost": [
            "cost", "expense", "expenses", "total_cost", "cogs", "spend", "expenditure", "budget",
        ],
        "quantity": [
            "quantity", "qty", "units", "units_sold", "item_count", "volume",
        ],
        "discount": [
            "discount", "discount_rate", "discount_pct", "rebate",
        ],
        "price": [
            "price", "unit_price", "selling_price", "mrp", "rate", "fee",
        ],
        "salary": [
            "salary", "annual_salary", "monthly_salary", "employee_salary",
            "compensation", "pay", "wage", "ctc",
        ],
        "balance": [
            "balance", "account_balance", "current_balance", "closing_balance",
        ],
        "transaction_amount": [
            "transaction_amount", "transaction_value", "payment_amount", "amount", "total_amount",
        ],
        "rating": [
            "rating", "score", "satisfaction", "csat", "nps", "review_score", "gpa", "marks",
        ],
        "order_id": [
            "order_id", "order_number", "order_no", "invoice_id", "transaction_id",
        ],
        "customer_id": [
            "customer_id", "client_id", "user_id", "account_id", "member_id",
        ],
        "employee_id": [
            "employee_id", "emp_id", "staff_id", "worker_id",
        ],
        "date": [
            "date", "order_date", "transaction_date", "created_at", "timestamp",
            "ship_date", "invoice_date", "hire_date", "signup_date", "month", "year",
        ],
        "status": [
            "status", "employee_status", "attrition", "employment_status",
            "churn", "churned", "is_churned", "outcome", "state", "stage",
        ],
        "category": [
            "category", "segment", "department", "region", "product_category",
            "industry", "channel", "country", "city", "type",
        ],
    }

    suggestions: dict[str, list[str]] = {}
    normalized_columns = {
        column: normalize_name(column)
        for column in df.columns
    }

    for role, possible_names in aliases.items():
        candidates = []
        for column, normalized in normalized_columns.items():
            for alias in possible_names:
                if (
                    normalized == alias
                    or alias in normalized.split("_")
                    or normalized.startswith(alias + "_")
                    or normalized.endswith("_" + alias)
                ):
                    candidates.append(str(column))
                    break
        if candidates:
            suggestions[role] = candidates

    return suggestions


def suggest_semantic_columns_with_ai(
    df: pd.DataFrame,
    use_ai: bool = False,
) -> tuple[dict[str, list[str]], dict[str, Any]]:
    """
    Combine heuristic semantic matching with optional Groq AI column understanding
    for unfamiliar datasets, falling back automatically if Groq limits are reached.
    """
    suggestions = suggest_semantic_columns(df)
    ai_meta: dict[str, Any] = {"mode": "rule_based", "ai_insights": None}

    if not use_ai:
        return suggestions, ai_meta

    col_info = [
        {
            "column": str(col),
            "dtype": str(df[col].dtype),
            "samples": [str(v)[:30] for v in df[col].dropna().head(3).tolist()],
        }
        for col in df.columns[:35]
    ]

    prompt = f"""
You are a Business Intelligence analyst mapping columns of an unknown dataset to standard KPI roles.
Allowed roles: {sorted(ALLOWED_SEMANTIC_ROLES)}

Columns:
{json.dumps(col_info, indent=2)}

Return ONLY valid JSON:
{{
  "role_mapping": {{
    "<allowed_role>": "<exact_column_name>"
  }},
  "domain_summary": "1 sentence describing the dataset domain (e.g., Retail Sales, HR Workforce, Healthcare, Finance)"
}}
Only map roles when a column clearly matches that meaning.
"""
    ok, parsed, meta = invoke_llm_safe(prompt, expect_json=True)
    ai_meta = meta
    if ok and isinstance(parsed, dict):
        ai_map = parsed.get("role_mapping") or {}
        for role, col in ai_map.items():
            if role in ALLOWED_SEMANTIC_ROLES and col in df.columns:
                existing = suggestions.get(role, [])
                if col not in existing:
                    suggestions[role] = [col] + existing
        ai_meta["domain_summary"] = parsed.get("domain_summary")

    return suggestions, ai_meta


# --------------------------------------------------
# STEP 3: GENERAL NUMERICAL KPIs
# --------------------------------------------------

def calculate_general_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate summary statistics (count, sum, mean, median, min, max, std) for all numeric columns."""
    numerical_columns = df.select_dtypes(include="number").columns.tolist()

    report: dict[str, Any] = {
        "record_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "numerical_metrics": {},
    }

    for column in numerical_columns:
        series = df[column].dropna()
        if series.empty:
            continue

        report["numerical_metrics"][str(column)] = {
            "count": int(series.count()),
            "sum": round(float(series.sum()), 2),
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "minimum": round(float(series.min()), 2),
            "maximum": round(float(series.max()), 2),
            "standard_deviation": round(float(series.std()), 2) if len(series) > 1 else 0.0,
        }

    report["unique_counts"] = {
        str(column): int(df[column].nunique())
        for column in df.columns
    }
    return report


# --------------------------------------------------
# STEP 4: VALIDATE CONFIRMED SEMANTIC MAPPING
# --------------------------------------------------

def validate_semantic_mapping(df: pd.DataFrame, semantic_mapping: dict | None) -> dict[str, str]:
    """Validate that all semantic mapping keys and column names are supported and present."""
    if semantic_mapping is None:
        return {}
    if not isinstance(semantic_mapping, dict):
        raise TypeError("semantic_mapping must be a dictionary.")

    cleaned: dict[str, str] = {}
    for role, column in semantic_mapping.items():
        if not column:
            continue
        if role not in ALLOWED_SEMANTIC_ROLES:
            raise ValueError(f"Unsupported semantic role: {role}")
        if column not in df.columns:
            raise ValueError(f"Column '{column}' does not exist in the dataset.")
        cleaned[role] = column

    return cleaned


# --------------------------------------------------
# STEP 5: KPI VALUE FORMATTING & BUSINESS KPIs
# --------------------------------------------------

def format_kpi_value(value: Any, unit_type: str = "number") -> str:
    """Format KPI numbers cleanly according to their semantic unit type."""
    if value is None:
        return "N/A"
    if not isinstance(value, (int, float, np.number)):
        return str(value)

    num = float(value)
    if unit_type == "percent":
        return f"{num:,.2f}%"
    if unit_type == "currency":
        return f"{num:,.2f}"
    if unit_type == "integer":
        return f"{int(round(num)):,}"
    if unit_type == "ratio":
        return f"{num:,.2f}x"
    return f"{num:,.2f}"


def _build_kpi_card(
    key: str,
    label: str,
    value: Any,
    unit_type: str,
    category: str,
    description: str,
) -> dict[str, Any]:
    """Build a structured KPI card entry with display formatting and metadata."""
    return {
        "key": key,
        "label": label,
        "value": value,
        "formatted_value": format_kpi_value(value, unit_type),
        "unit_type": unit_type,
        "category": category,
        "description": description,
    }


def calculate_business_kpis(
    df: pd.DataFrame,
    semantic_mapping: dict[str, str] | None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """
    Calculate business-specific KPIs from semantic column mappings,
    returning both the flat dict (backward-compatible) and formatted KPI cards.
    """
    mapping = validate_semantic_mapping(df, semantic_mapping)
    report: dict[str, Any] = {}
    cards: list[dict[str, Any]] = []

    # 1. Sales / Revenue
    if "sales" in mapping:
        sales = pd.to_numeric(df[mapping["sales"]], errors="coerce").dropna()
        if not sales.empty:
            total_sales = round(float(sales.sum()), 2)
            avg_sales = round(float(sales.mean()), 2)
            report["total_sales"] = total_sales
            report["average_sale_value"] = avg_sales
            cards.append(_build_kpi_card(
                "total_sales", "Total Revenue / Sales", total_sales, "currency",
                "Revenue", f"Sum of '{mapping['sales']}' across {len(sales):,} records",
            ))
            cards.append(_build_kpi_card(
                "average_sale_value", "Average Sale Value", avg_sales, "currency",
                "Revenue", f"Mean per-record value of '{mapping['sales']}'",
            ))

    # 2. Profit & Margin
    if "profit" in mapping:
        profit = pd.to_numeric(df[mapping["profit"]], errors="coerce").dropna()
        if not profit.empty:
            total_profit = round(float(profit.sum()), 2)
            profitable_rate = round(float((profit > 0).mean() * 100), 2)
            report["total_profit"] = total_profit
            report["profitable_records_percentage"] = profitable_rate
            cards.append(_build_kpi_card(
                "total_profit", "Total Net Profit", total_profit, "currency",
                "Profitability", f"Sum of '{mapping['profit']}'",
            ))
            cards.append(_build_kpi_card(
                "profitable_records_percentage", "Profitable Rate", profitable_rate, "percent",
                "Profitability", "Share of records with positive profit",
            ))

    if "sales" in mapping and "profit" in mapping:
        sales_sum = pd.to_numeric(df[mapping["sales"]], errors="coerce").sum()
        profit_sum = pd.to_numeric(df[mapping["profit"]], errors="coerce").sum()
        if sales_sum != 0:
            margin_pct = round(float((profit_sum / sales_sum) * 100), 2)
            report["profit_margin_percentage"] = margin_pct
            cards.append(_build_kpi_card(
                "profit_margin_percentage", "Profit Margin", margin_pct, "percent",
                "Profitability", "Total Profit divided by Total Sales",
            ))
        else:
            report["profit_margin_percentage"] = None

    # 3. Cost & ROI
    if "cost" in mapping:
        cost = pd.to_numeric(df[mapping["cost"]], errors="coerce").dropna()
        if not cost.empty:
            total_cost = round(float(cost.sum()), 2)
            report["total_cost"] = total_cost
            cards.append(_build_kpi_card(
                "total_cost", "Total Cost / Expense", total_cost, "currency",
                "Cost", f"Sum of '{mapping['cost']}'",
            ))
            if "profit" in report:
                pass
            if "total_profit" in report and total_cost > 0:
                roi = round((report["total_profit"] / total_cost) * 100, 2)
                report["return_on_cost_percentage"] = roi
                cards.append(_build_kpi_card(
                    "return_on_cost_percentage", "Return on Cost (ROI)", roi, "percent",
                    "Efficiency", "Total Profit relative to Total Cost",
                ))

    # 4. Orders & Average Order Value
    if "order_id" in mapping:
        unique_orders = int(df[mapping["order_id"]].nunique())
        report["total_orders"] = unique_orders
        cards.append(_build_kpi_card(
            "total_orders", "Total Unique Orders", unique_orders, "integer",
            "Volume", f"Distinct values in '{mapping['order_id']}'",
        ))
        if "sales" in mapping and unique_orders > 0:
            sales_sum = pd.to_numeric(df[mapping["sales"]], errors="coerce").sum()
            aov = round(float(sales_sum / unique_orders), 2)
            report["average_order_value"] = aov
            cards.append(_build_kpi_card(
                "average_order_value", "Average Order Value (AOV)", aov, "currency",
                "Revenue", "Total Revenue divided by unique orders",
            ))

    # 5. Quantity & Discount
    if "quantity" in mapping:
        qty = pd.to_numeric(df[mapping["quantity"]], errors="coerce").dropna()
        if not qty.empty:
            total_qty = round(float(qty.sum()), 2)
            report["total_units"] = total_qty
            cards.append(_build_kpi_card(
                "total_units", "Total Units / Volume", total_qty, "integer",
                "Volume", f"Total across '{mapping['quantity']}'",
            ))

    if "discount" in mapping:
        disc = pd.to_numeric(df[mapping["discount"]], errors="coerce").dropna()
        if not disc.empty:
            avg_disc = float(disc.mean())
            # Convert 0..1 fraction discounts to percentage automatically
            disc_pct = round(avg_disc * 100, 2) if disc.max() <= 1.0 else round(avg_disc, 2)
            report["average_discount_percentage"] = disc_pct
            cards.append(_build_kpi_card(
                "average_discount_percentage", "Average Discount", disc_pct, "percent",
                "Pricing", f"Mean discount across '{mapping['discount']}'",
            ))

    # 6. Workforce / Salary & Customers
    if "salary" in mapping:
        salary = pd.to_numeric(df[mapping["salary"]], errors="coerce").dropna()
        if not salary.empty:
            avg_sal = round(float(salary.mean()), 2)
            med_sal = round(float(salary.median()), 2)
            payroll = round(float(salary.sum()), 2)
            report["average_salary"] = avg_sal
            report["median_salary"] = med_sal
            report["total_payroll"] = payroll
            cards.append(_build_kpi_card(
                "average_salary", "Average Salary", avg_sal, "currency",
                "Workforce", f"Mean of '{mapping['salary']}'",
            ))
            cards.append(_build_kpi_card(
                "total_payroll", "Total Payroll", payroll, "currency",
                "Workforce", f"Total compensation in '{mapping['salary']}'",
            ))

    if "customer_id" in mapping:
        unique_cust = int(df[mapping["customer_id"]].nunique())
        report["unique_customers"] = unique_cust
        cards.append(_build_kpi_card(
            "unique_customers", "Unique Customers", unique_cust, "integer",
            "Customers", f"Distinct '{mapping['customer_id']}'",
        ))

    if "balance" in mapping:
        balance = pd.to_numeric(df[mapping["balance"]], errors="coerce").dropna()
        if not balance.empty:
            avg_bal = round(float(balance.mean()), 2)
            report["average_balance"] = avg_bal
            cards.append(_build_kpi_card(
                "average_balance", "Average Account Balance", avg_bal, "currency",
                "Finance", f"Mean of '{mapping['balance']}'",
            ))

    if "transaction_amount" in mapping:
        amount = pd.to_numeric(df[mapping["transaction_amount"]], errors="coerce").dropna()
        if not amount.empty:
            tot_tx = round(float(amount.sum()), 2)
            avg_tx = round(float(amount.mean()), 2)
            report["total_transaction_value"] = tot_tx
            report["average_transaction_value"] = avg_tx
            cards.append(_build_kpi_card(
                "total_transaction_value", "Total Transaction Value", tot_tx, "currency",
                "Finance", f"Sum of '{mapping['transaction_amount']}'",
            ))
            cards.append(_build_kpi_card(
                "average_transaction_value", "Average Transaction Value", avg_tx, "currency",
                "Finance", f"Mean of '{mapping['transaction_amount']}'",
            ))

    if "rating" in mapping:
        rating = pd.to_numeric(df[mapping["rating"]], errors="coerce").dropna()
        if not rating.empty:
            avg_rating = round(float(rating.mean()), 2)
            report["average_rating"] = avg_rating
            cards.append(_build_kpi_card(
                "average_rating", "Average Score / Rating", avg_rating, "number",
                "Quality", f"Mean of '{mapping['rating']}' (max {rating.max():,.2f})",
            ))

    # 7. Fallback domain KPIs when no standard roles matched (unknown dataset support!)
    if not cards:
        non_id_nums = [
            col for col in df.select_dtypes(include="number").columns
            if not any(tok in str(col).lower() for tok in ["id", "zip", "code", "index"])
        ]
        for col in non_id_nums[:4]:
            s = df[col].dropna()
            if s.empty:
                continue
            mean_val = round(float(s.mean()), 2)
            sum_val = round(float(s.sum()), 2)
            cards.append(_build_kpi_card(
                f"total_{normalize_name(col)}",
                f"Total {col}",
                sum_val,
                "number",
                "Dataset Metric",
                f"Sum across {len(s):,} non-null records",
            ))
            cards.append(_build_kpi_card(
                f"avg_{normalize_name(col)}",
                f"Average {col}",
                mean_val,
                "number",
                "Dataset Metric",
                f"Median: {s.median():,.2f} · Range: {s.min():,.2f} – {s.max():,.2f}",
            ))

    return report, cards


# --------------------------------------------------
# STEP 6: GROUP-WISE KPI ANALYSIS
# --------------------------------------------------

def calculate_grouped_metrics(
    df: pd.DataFrame,
    group_columns: list[str],
    metric_columns: list[str],
    aggregation: str = "sum",
) -> list[dict]:
    """Calculate grouped metrics (e.g., category-wise sales or department-wise average salary)."""
    if not group_columns:
        raise ValueError("At least one grouping column is required.")
    if aggregation not in {"sum", "mean", "median", "count"}:
        raise ValueError("Unsupported aggregation method.")

    for column in group_columns + metric_columns:
        if column not in df.columns:
            raise ValueError(f"Column '{column}' does not exist.")

    if aggregation != "count":
        for column in metric_columns:
            if not pd.api.types.is_numeric_dtype(df[column]):
                raise TypeError(f"Column '{column}' must be numerical for this aggregation.")

    grouped = df.groupby(group_columns, dropna=False)
    if aggregation == "count":
        result = grouped.size().reset_index(name="record_count")
    else:
        result = getattr(grouped[metric_columns], aggregation)().reset_index()

    return result.to_dict(orient="records")


# --------------------------------------------------
# STEP 7: PERIOD-WISE COMPARISON
# --------------------------------------------------

def calculate_period_comparison(
    df: pd.DataFrame,
    date_column: str,
    metric_column: str,
    aggregation: str = "sum",
    frequency: str = "MS",
) -> list[dict]:
    """Compare a numerical metric over time (MS=Monthly, QS=Quarterly, YS=Yearly)."""
    if date_column not in df.columns:
        raise ValueError("Date column does not exist.")
    if metric_column not in df.columns:
        raise ValueError("Metric column does not exist.")
    if aggregation not in {"sum", "mean", "median"}:
        raise ValueError("Unsupported aggregation.")

    working_df = df[[date_column, metric_column]].copy()
    working_df[date_column] = pd.to_datetime(working_df[date_column], errors="coerce")
    working_df[metric_column] = pd.to_numeric(working_df[metric_column], errors="coerce")
    working_df = working_df.dropna()

    if working_df.empty:
        return []

    period_data = (
        working_df
        .groupby(pd.Grouper(key=date_column, freq=frequency))[metric_column]
        .agg(aggregation)
        .dropna()
        .sort_index()
    )

    comparison = pd.DataFrame({
        "period": period_data.index.strftime("%Y-%m-%d"),
        "value": period_data.values,
    })
    comparison["previous_period_value"] = period_data.shift(1).values
    comparison["percentage_change"] = (period_data.pct_change() * 100).values
    comparison = comparison.replace([np.inf, -np.inf], np.nan)
    comparison = comparison.astype(object).where(pd.notna(comparison), None)
    return comparison.to_dict(orient="records")


# --------------------------------------------------
# STEP 8: MAIN KPI ENGINE
# --------------------------------------------------

def run_kpi_engine(
    df: pd.DataFrame,
    semantic_mapping: dict[str, str] | None = None,
    group_columns: list[str] | None = None,
    metric_columns: list[str] | None = None,
    aggregation: str = "sum",
    date_column: str | None = None,
    period_metric: str | None = None,
    period_frequency: str = "MS",
    use_ai: bool = False,
) -> dict[str, Any]:
    """
    Execute the complete KPI pipeline:
    1. Suggest semantic column mappings (with optional Groq AI + fallback).
    2. Auto-apply top confident suggestions if caller sent an empty mapping.
    3. Compute general numerical KPIs & business-specific formatted KPI cards.
    4. Optionally compute grouped breakdowns and period-over-period comparisons.
    """
    validate_dataset(df)

    group_columns = group_columns or []
    metric_columns = metric_columns or []

    # 1. Suggest business meanings (optionally enhanced by Groq AI)
    suggestions, ai_meta = suggest_semantic_columns_with_ai(df, use_ai=use_ai)

    # 2. If user provided no manual mapping, auto-apply the top detected candidate per role
    effective_mapping = dict(semantic_mapping or {})
    if not effective_mapping:
        for role, candidates in suggestions.items():
            if candidates:
                effective_mapping[role] = candidates[0]

    # 3. General-purpose numerical KPIs
    general_kpis = calculate_general_kpis(df)

    # 4. Business-specific KPIs & formatted cards
    business_kpis, formatted_kpis = calculate_business_kpis(df, effective_mapping)

    # 5. Automatic group breakdown if none explicitly passed
    grouped_metrics = None
    if group_columns:
        grouped_metrics = calculate_grouped_metrics(
            df, group_columns, metric_columns, aggregation
        )
    elif "category" in effective_mapping and any(
        k in effective_mapping for k in ("sales", "profit", "salary", "transaction_amount")
    ):
        primary_cat = effective_mapping["category"]
        primary_num = next(
            effective_mapping[k]
            for k in ("sales", "profit", "salary", "transaction_amount")
            if k in effective_mapping
        )
        if pd.api.types.is_numeric_dtype(df[primary_num]) and df[primary_cat].nunique() <= 25:
            grouped_metrics = calculate_grouped_metrics(
                df, [primary_cat], [primary_num], "sum"
            )

    # 6. Period-wise comparison
    period_comparison = None
    if date_column and period_metric:
        period_comparison = calculate_period_comparison(
            df, date_column, period_metric, aggregation, period_frequency
        )

    return {
        "dataset_overview": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
        },
        "ai_mode": ai_meta.get("mode", "rule_based"),
        "ai_fallback_reason": ai_meta.get("reason"),
        "domain_summary": ai_meta.get("domain_summary"),
        "semantic_suggestions": suggestions,
        "confirmed_semantic_mapping": effective_mapping,
        "general_kpis": general_kpis,
        "business_kpis": business_kpis,
        "formatted_kpis": formatted_kpis,
        "grouped_metrics": grouped_metrics,
        "period_comparison": period_comparison,
    }
