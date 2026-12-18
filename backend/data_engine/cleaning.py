"""
Intelligent & Automated Data Cleaning Engine for InsightForge AI.

Supports any unknown CSV/Excel dataset with two execution modes:
1. Groq AI-Assisted Auto-Cleaning (`use_ai=True`):
   - Inspects compact column statistics (names, dtypes, missing %, skewness, IQR outlier count,
     and safe sample values) via Groq API to generate a column-by-column cleaning plan.
   - Automatically falls back to the built-in statistical rule engine if Groq rate/token limits
     are exceeded or the API is unavailable.
2. Built-in Statistical & Rule-Based Engine (`use_ai=False` or fallback):
   - Normalizes placeholder strings ("null", "N/A", "-", etc.) into proper NaNs.
   - Removes exact duplicate rows and completely empty rows/columns.
   - Trims whitespace and normalizes dirty numeric strings (e.g., "$1,250.00", "45%").
   - Imputes missing values intelligently (skew-aware median/mean for numeric, mode/"Unknown" for text).
   - Handles extreme numeric outliers via IQR Winsorization (capping) while preserving record counts.
"""

import json
import re
from typing import Any

import numpy as np
import pandas as pd

from backend.agents.llm_client import invoke_llm_safe


# Common string tokens that represent missing data across unknown business datasets
MISSING_PLACEHOLDERS = {
    "",
    "na",
    "n/a",
    "nan",
    "null",
    "none",
    "nil",
    "-",
    "--",
    "?",
    "unknown",
    "missing",
}


def _is_identifier_like(column_name: str, series: pd.Series) -> bool:
    """Detect whether a column looks like a unique ID/code so we do not cap or distort its values."""
    name_lower = str(column_name).lower()
    if any(tok in name_lower for tok in ["id", "code", "zip", "postal", "phone", "ssn", "sku"]):
        return True
    if len(series) > 10 and series.nunique(dropna=True) == len(series.dropna()):
        if pd.api.types.is_integer_dtype(series):
            return True
    return False


def _try_parse_dirty_numeric(series: pd.Series) -> tuple[pd.Series | None, bool]:
    """
    Attempt to parse text columns containing formatted numbers such as '$1,250.50', '42%', or '(150)'.
    Returns (converted_series, True) only if >= 80% of non-null text values parse cleanly.
    """
    if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return None, False

    non_null = series.dropna().astype(str).str.strip()
    if non_null.empty or len(non_null) < 3:
        return None, False

    # Avoid converting date-like strings into numbers
    sample_joined = " ".join(non_null.head(10).tolist())
    if re.search(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", sample_joined):
        return None, False

    # Strip currency symbols, commas, spaces, percent signs; convert "(123)" accounting negatives to "-123"
    cleaned_text = (
        non_null
        .str.replace(r"^\((.+)\)$", r"-\1", regex=True)
        .str.replace(r"[$€£₹,\s%]", "", regex=True)
    )
    parsed = pd.to_numeric(cleaned_text, errors="coerce")
    success_ratio = float(parsed.notna().mean())

    if success_ratio >= 0.80:
        full_cleaned = (
            series.astype(str)
            .str.strip()
            .str.replace(r"^\((.+)\)$", r"-\1", regex=True)
            .str.replace(r"[$€£₹,\s%]", "", regex=True)
        )
        full_parsed = pd.to_numeric(full_cleaned, errors="coerce")
        return full_parsed, True

    return None, False


def _build_schema_summary_for_ai(df: pd.DataFrame) -> list[dict[str, Any]]:
    """
    Create a compact, privacy-conscious per-column diagnostic summary for Groq AI planning.
    Never sends the full dataset; only sends metadata, missing counts, and up to 4 sample values.
    """
    summary = []
    for col in df.columns[:40]:  # Cap at 40 columns to stay well within token limits
        s = df[col]
        missing_count = int(s.isna().sum())
        missing_pct = round((missing_count / max(len(df), 1)) * 100, 2)
        item: dict[str, Any] = {
            "column": str(col),
            "dtype": str(s.dtype),
            "missing_count": missing_count,
            "missing_pct": missing_pct,
            "unique_count": int(s.nunique(dropna=True)),
            "samples": [str(v)[:40] for v in s.dropna().head(4).tolist()],
        }
        if pd.api.types.is_numeric_dtype(s) and s.notna().sum() >= 4:
            q1 = float(s.quantile(0.25))
            q3 = float(s.quantile(0.75))
            iqr = q3 - q1
            outliers = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()) if iqr > 0 else 0
            item["skewness"] = round(float(s.skew()), 2) if s.nunique() > 1 else 0.0
            item["iqr_outliers"] = outliers
        summary.append(item)
    return summary


def _request_ai_cleaning_plan(
    df: pd.DataFrame,
    handle_outliers: bool,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """
    Ask Groq AI to design a structured JSON cleaning plan based on column diagnostics.
    Falls back cleanly if Groq rate limits are hit or JSON parsing fails.
    """
    schema_summary = _build_schema_summary_for_ai(df)
    prompt = f"""
You are a senior data engineer cleaning an unknown tabular dataset.
Dataset shape: {df.shape[0]} rows x {df.shape[1]} columns.
Outlier handling requested: {handle_outliers}.

Column diagnostics:
{json.dumps(schema_summary, indent=2)}

Return ONLY valid JSON with this exact schema:
{{
  "summary_reasoning": "1-2 sentence explanation of key quality issues found",
  "drop_columns": ["column_names_that_are_completely_useless_or_over_90pct_missing"],
  "column_plans": {{
    "<column_name>": {{
      "imputation": "median | mean | mode | zero | unknown | none",
      "outlier_action": "cap_iqr | none",
      "reason": "short explanation"
    }}
  }}
}}

Rules:
- Only include a column in drop_columns if it has >90% missing values or only 1 unique value and looks useless.
- Never drop target-like or meaningful metric columns.
- Use "cap_iqr" only on continuous numeric columns with outliers, never on IDs/dates/codes.
- Use "median" for skewed numeric columns, "mean" for symmetric numeric columns, "mode" or "unknown" for categorical columns.
"""
    ok, parsed, meta = invoke_llm_safe(prompt, expect_json=True)
    if ok and isinstance(parsed, dict):
        return parsed, meta
    return None, meta


def clean_dataset(
    df: pd.DataFrame,
    use_ai: bool = False,
    handle_outliers: bool = True,
    outlier_strategy: str = "cap",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Clean any unknown dataset by normalizing placeholders, removing duplicates,
    converting dirty numeric text, imputing missing values, and capping extreme outliers.

    Args:
        df: Input Pandas DataFrame.
        use_ai: If True, consult Groq AI to plan column-specific cleaning strategies
                with automatic fallback to built-in statistical rules on limit/error.
        handle_outliers: Whether to cap extreme numeric outliers using the IQR method.
        outlier_strategy: 'cap' (Winsorize to IQR bounds) or 'none'.

    Returns:
        (cleaned_df, report_dict)
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    original_shape = (int(df.shape[0]), int(df.shape[1]))
    cleaned_df = df.copy(deep=True)
    steps_summary: list[str] = []

    # ---------------------------------------------------------
    # STEP 1: TRIM TEXT & NORMALIZE PLACEHOLDER MISSING STRINGS
    # ---------------------------------------------------------
    placeholders_replaced = 0
    text_columns = cleaned_df.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        def _clean_text_cell(val):
            nonlocal placeholders_replaced
            if isinstance(val, str):
                stripped = re.sub(r"\s+", " ", val.strip())
                if stripped.lower() in MISSING_PLACEHOLDERS:
                    placeholders_replaced += 1
                    return np.nan
                return stripped
            return val

        cleaned_df[column] = cleaned_df[column].apply(_clean_text_cell)

    if placeholders_replaced > 0:
        steps_summary.append(
            f"Normalized {placeholders_replaced} placeholder strings (e.g. 'N/A', 'null', '-') into true missing values."
        )

    # ---------------------------------------------------------
    # STEP 2: REMOVE COMPLETELY EMPTY ROWS / COLUMNS & DUPLICATES
    # ---------------------------------------------------------
    before_empty_rows = len(cleaned_df)
    cleaned_df = cleaned_df.dropna(how="all")
    empty_rows_removed = before_empty_rows - len(cleaned_df)

    empty_columns_dropped = [
        str(col) for col in cleaned_df.columns if cleaned_df[col].isna().all()
    ]
    if empty_columns_dropped:
        cleaned_df = cleaned_df.drop(columns=empty_columns_dropped)
        steps_summary.append(
            f"Dropped {len(empty_columns_dropped)} completely empty column(s): {', '.join(empty_columns_dropped)}."
        )

    duplicates_removed = int(cleaned_df.duplicated().sum())
    if duplicates_removed > 0:
        cleaned_df = cleaned_df.drop_duplicates().reset_index(drop=True)
        steps_summary.append(f"Removed {duplicates_removed} duplicate row(s).")
    else:
        cleaned_df = cleaned_df.reset_index(drop=True)

    # ---------------------------------------------------------
    # STEP 3: SMART NUMERIC PARSING FOR DIRTY STRING COLUMNS
    # ---------------------------------------------------------
    type_conversions: list[dict[str, str]] = []
    for column in list(cleaned_df.select_dtypes(include=["object", "string"]).columns):
        converted_series, was_converted = _try_parse_dirty_numeric(cleaned_df[column])
        if was_converted and converted_series is not None:
            cleaned_df[column] = converted_series
            type_conversions.append(
                {"column": str(column), "from": "text", "to": "numeric"}
            )

    if type_conversions:
        cols_str = ", ".join(item["column"] for item in type_conversions)
        steps_summary.append(
            f"Converted formatted text columns to numeric: {cols_str}."
        )

    # ---------------------------------------------------------
    # STEP 4: OPTIONAL GROQ AI CLEANING PLAN (WITH FALLBACK)
    # ---------------------------------------------------------
    mode_used = "rule_based"
    fallback_reason = None
    ai_plan: dict[str, Any] | None = None

    if use_ai:
        ai_plan, ai_meta = _request_ai_cleaning_plan(
            cleaned_df,
            handle_outliers=handle_outliers and outlier_strategy != "none",
        )
        mode_used = ai_meta.get("mode", "default_fallback")
        fallback_reason = ai_meta.get("reason")
        if ai_plan:
            steps_summary.append(
                f"Groq AI analyzed column quality: {ai_plan.get('summary_reasoning', 'Applied AI-recommended plan.')}"
            )
            # Safely drop only columns AI flagged that truly have >85% missing or <=1 unique value
            ai_drops = [
                c for c in (ai_plan.get("drop_columns") or [])
                if c in cleaned_df.columns
                and (
                    cleaned_df[c].isna().mean() >= 0.85
                    or cleaned_df[c].nunique(dropna=True) <= 1
                )
            ]
            if ai_drops:
                cleaned_df = cleaned_df.drop(columns=ai_drops)
                empty_columns_dropped.extend([str(c) for c in ai_drops])
                steps_summary.append(
                    f"AI dropped low-signal/sparse columns (>85% missing or constant): {', '.join(ai_drops)}."
                )
        elif fallback_reason:
            steps_summary.append(fallback_reason)

    column_plans = (ai_plan or {}).get("column_plans") or {}

    # ---------------------------------------------------------
    # STEP 5: MISSING VALUE IMPUTATION (NUMERICAL, CATEGORICAL, BOOLEAN)
    # ---------------------------------------------------------
    missing_values_filled: dict[str, dict[str, Any]] = {}

    # 5a. Numerical columns
    numerical_columns = cleaned_df.select_dtypes(include="number").columns.tolist()
    for column in numerical_columns:
        null_count = int(cleaned_df[column].isna().sum())
        if null_count == 0:
            continue

        col_plan = column_plans.get(str(column), {})
        ai_imp = str(col_plan.get("imputation", "")).lower()

        series_valid = cleaned_df[column].dropna()
        if series_valid.empty:
            continue

        # Choose imputation strategy (AI suggestion or skew-aware statistical default)
        if ai_imp == "mean":
            strategy = "mean"
            fill_val = float(series_valid.mean())
        elif ai_imp == "zero":
            strategy = "zero"
            fill_val = 0.0
        elif ai_imp == "median":
            strategy = "median"
            fill_val = float(series_valid.median())
        else:
            skew_val = abs(float(series_valid.skew())) if series_valid.nunique() > 2 else 0.0
            if skew_val > 1.0:
                strategy = "median (skew-safe)"
                fill_val = float(series_valid.median())
            else:
                strategy = "mean" if series_valid.nunique() > 5 else "median"
                fill_val = float(series_valid.mean() if strategy == "mean" else series_valid.median())

        cleaned_df[column] = cleaned_df[column].fillna(fill_val)
        missing_values_filled[str(column)] = {
            "count": null_count,
            "strategy": strategy,
            "fill_value": round(fill_val, 4),
            "reason": col_plan.get("reason") or "Imputed missing numerical values",
        }

    # 5b. Categorical / text columns
    categorical_columns = cleaned_df.select_dtypes(
        include=["object", "string", "category"]
    ).columns.tolist()
    for column in categorical_columns:
        null_count = int(cleaned_df[column].isna().sum())
        if null_count == 0:
            continue

        col_plan = column_plans.get(str(column), {})
        ai_imp = str(col_plan.get("imputation", "")).lower()
        mode_values = cleaned_df[column].mode(dropna=True)

        if ai_imp == "unknown" or mode_values.empty:
            strategy = "constant ('Unknown')"
            fill_val = "Unknown"
        else:
            strategy = "mode"
            fill_val = mode_values.iloc[0]

        cleaned_df[column] = cleaned_df[column].fillna(fill_val)
        missing_values_filled[str(column)] = {
            "count": null_count,
            "strategy": strategy,
            "fill_value": str(fill_val),
            "reason": col_plan.get("reason") or "Imputed missing categorical values",
        }

    # 5c. Boolean columns
    boolean_columns = cleaned_df.select_dtypes(include="bool").columns.tolist()
    for column in boolean_columns:
        null_count = int(cleaned_df[column].isna().sum())
        if null_count == 0:
            continue
        cleaned_df[column] = cleaned_df[column].fillna(False)
        missing_values_filled[str(column)] = {
            "count": null_count,
            "strategy": "default (False)",
            "fill_value": False,
            "reason": "Imputed missing boolean values",
        }

    if missing_values_filled:
        total_filled = sum(v["count"] for v in missing_values_filled.values())
        steps_summary.append(
            f"Imputed {total_filled} missing cell(s) across {len(missing_values_filled)} column(s)."
        )

    # ---------------------------------------------------------
    # STEP 6: OUTLIER HANDLING (IQR WINSORIZATION / CAPPING)
    # ---------------------------------------------------------
    outliers_handled: dict[str, dict[str, Any]] = {}
    if handle_outliers and outlier_strategy != "none":
        for column in cleaned_df.select_dtypes(include="number").columns:
            series = cleaned_df[column]
            if series.nunique(dropna=True) <= 10 or _is_identifier_like(str(column), series):
                continue

            col_plan = column_plans.get(str(column), {})
            if use_ai and col_plan.get("outlier_action") == "none":
                continue

            q1 = float(series.quantile(0.25))
            q3 = float(series.quantile(0.75))
            iqr = q3 - q1
            if iqr <= 0:
                continue

            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            outlier_mask = (series < lower_bound) | (series > upper_bound)
            outlier_count = int(outlier_mask.sum())

            if outlier_count > 0:
                # Preserve integer dtype cleanly if column was integer
                if pd.api.types.is_integer_dtype(series):
                    cleaned_df[column] = series.clip(
                        lower=round(lower_bound),
                        upper=round(upper_bound),
                    ).astype(series.dtype)
                else:
                    cleaned_df[column] = series.clip(
                        lower=lower_bound,
                        upper=upper_bound,
                    )

                outliers_handled[str(column)] = {
                    "count": outlier_count,
                    "lower_bound": round(lower_bound, 4),
                    "upper_bound": round(upper_bound, 4),
                    "action": "capped_iqr",
                }

    if outliers_handled:
        total_outliers = sum(v["count"] for v in outliers_handled.values())
        steps_summary.append(
            f"Capped {total_outliers} extreme outlier value(s) across {len(outliers_handled)} numeric column(s) using IQR bounds."
        )

    if not steps_summary:
        steps_summary.append("Dataset is already clean — no duplicates, missing values, or extreme anomalies required changes.")

    # ---------------------------------------------------------
    # STEP 7: BUILD COMPREHENSIVE AUDIT REPORT
    # ---------------------------------------------------------
    report: dict[str, Any] = {
        "mode_used": mode_used,
        "fallback_reason": fallback_reason,
        "original_shape": original_shape,
        "cleaned_shape": (int(cleaned_df.shape[0]), int(cleaned_df.shape[1])),
        "duplicates_removed": duplicates_removed,
        "empty_rows_removed": int(empty_rows_removed),
        "empty_columns_dropped": empty_columns_dropped,
        "placeholders_normalized": placeholders_replaced,
        "type_conversions": type_conversions,
        "missing_values_filled": missing_values_filled,
        "outliers_handled": outliers_handled,
        "remaining_missing_values": int(cleaned_df.isnull().sum().sum()),
        "ai_cleaning_plan": ai_plan,
        "steps_summary": steps_summary,
    }

    return cleaned_df, report
