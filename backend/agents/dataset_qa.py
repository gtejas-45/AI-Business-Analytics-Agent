"""
Direct Dataset Question-Answering Engine (Strict Grounding + Groq Fallback).

Answers natural-language business questions directly from the active Pandas DataFrame
using deterministic Python computations. Used:
1. When the user turns OFF Groq LLM agents (fast, free, 100% dataset-grounded mode).
2. As the automatic fallback whenever Groq API rate/token limits are exceeded.

Strict Grounding Rule:
- Only answers using columns, categories, and values present in the active DataFrame.
- If a question asks about unrelated world knowledge or missing columns, clearly informs
  the user that the answer is not in the dataset and lists available columns.
"""

import re
from typing import Any

import numpy as np
import pandas as pd


# Keywords indicating the user is asking about dataset structure, stats, or business analytics
DATASET_INTENT_KEYWORDS = {
    "dataset", "data", "row", "rows", "column", "columns", "table", "record", "records",
    "total", "sum", "average", "avg", "mean", "median", "min", "minimum", "max", "maximum",
    "count", "how many", "highest", "lowest", "top", "bottom", "best", "worst", "most", "least",
    "compare", "comparison", "trend", "month", "year", "date", "over time", "growth",
    "missing", "null", "empty", "duplicate", "duplicates", "outlier", "outliers", "anomaly",
    "correlation", "correlate", "relationship", "driver", "drivers", "why", "cause",
    "predict", "forecast", "summary", "summarize", "overview", "insight", "insights",
    "kpi", "distribution", "unique", "distinct", "percentage", "percent", "share", "rate",
    "show", "find", "calculate", "what is", "which", "list", "give me", "tell me",
}


def _normalize_text(text: str) -> str:
    """Lowercase text and collapse non-alphanumerics to spaces for matching."""
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def _find_mentioned_columns(question: str, df: pd.DataFrame) -> list[str]:
    """Identify dataset columns explicitly or closely referenced in the question."""
    q_lower = question.lower()
    q_norm = f" {_normalize_text(question)} "
    sorted_cols = sorted(df.columns.tolist(), key=lambda c: len(str(c)), reverse=True)
    matched: list[str] = []

    for col in sorted_cols:
        c_str = str(col)
        c_lower = c_str.lower()
        c_norm = _normalize_text(c_str)
        if c_lower in q_lower or (c_norm and f" {c_norm} " in q_norm):
            matched.append(c_str)
    return matched


def _find_mentioned_category_filters(
    question: str,
    df: pd.DataFrame,
    exclude_cols: set[str],
) -> list[tuple[str, str]]:
    """
    Detect if the user mentioned a specific category value (e.g., 'Technology', 'North', 'Male')
    so we can filter the dataset before computing metrics.
    """
    q_norm = f" {_normalize_text(question)} "
    matches: list[tuple[str, str]] = []
    cat_cols = df.select_dtypes(include=["object", "category", "string", "bool"]).columns

    for col in cat_cols:
        if str(col) in exclude_cols:
            continue
        if df[col].nunique(dropna=True) > 50:
            continue
        for val in df[col].dropna().astype(str).unique():
            val_norm = _normalize_text(val)
            if len(val_norm) >= 3 and f" {val_norm} " in q_norm:
                matches.append((str(col), val))
                break
    return matches


def _pick_primary_numeric_column(df: pd.DataFrame, mentioned_cols: list[str], preferred_metric: str | None = None) -> str | None:
    """Choose the most relevant numeric column for aggregation."""
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if not num_cols:
        return None

    if preferred_metric and preferred_metric in num_cols:
        return preferred_metric

    for col in mentioned_cols:
        if col in num_cols:
            return col

    preferred_names = ["sales", "revenue", "profit", "amount", "salary", "price", "cost", "total", "balance", "score"]
    for pref in preferred_names:
        for col in num_cols:
            if pref in str(col).lower():
                return str(col)

    non_id = [str(c) for c in num_cols if "id" not in str(c).lower() and "code" not in str(c).lower()]
    return non_id[0] if non_id else str(num_cols[0])


def _pick_primary_category_column(df: pd.DataFrame, mentioned_cols: list[str]) -> str | None:
    """Choose the most relevant categorical column for grouping."""
    cat_cols = df.select_dtypes(include=["object", "category", "string", "bool"]).columns.tolist()
    for col in mentioned_cols:
        if col in cat_cols:
            return col
    useful = [
        str(c) for c in cat_cols
        if 2 <= df[c].nunique(dropna=True) <= 25
        and not any(w in str(c).lower() for w in ["date", "time", "id", "name"])
    ]
    return useful[0] if useful else (str(cat_cols[0]) if cat_cols else None)


def _detect_aggregation(question: str) -> str:
    """Infer whether user is asking for sum, mean, median, min, max, or count."""
    q = question.lower()
    if any(w in q for w in ["average", "avg", "mean"]):
        return "mean"
    if "median" in q:
        return "median"
    if any(w in q for w in ["how many", "count", "number of"]):
        return "count"
    if any(w in q for w in ["minimum", "min ", "smallest", "lowest"]):
        return "min"
    if any(w in q for w in ["maximum", "max ", "largest", "highest", "biggest"]):
        return "max"
    return "sum"


def answer_question_from_dataset(
    question: str,
    df: pd.DataFrame,
    metric_column: str | None = None,
) -> dict[str, Any]:
    """
    Answer a user's question directly and strictly from the supplied DataFrame.
    Returns a structured dict with `direct_answer`, `evidence_rows`, and `in_scope`.
    """
    q = question.strip()
    q_lower = q.lower()
    mentioned_cols = _find_mentioned_columns(q, df)
    filter_pairs = _find_mentioned_category_filters(q, df, set(mentioned_cols))
    has_dataset_keyword = any(kw in q_lower for kw in DATASET_INTENT_KEYWORDS)

    # Check if question is completely outside the dataset (strict dataset grounding)
    if not mentioned_cols and not filter_pairs and not has_dataset_keyword:
        col_list = ", ".join(str(c) for c in df.columns[:15])
        suffix = "..." if len(df.columns) > 15 else ""
        return {
            "in_scope": False,
            "direct_answer": (
                f"I can only answer questions grounded in your uploaded dataset "
                f"({len(df):,} rows, {len(df.columns)} columns). Your question does not appear to "
                f"reference any available columns or data metrics.\n\n"
                f"**Available columns:** {col_list}{suffix}\n\n"
                f"Try asking something like: *\"What is the total and average of {df.columns[0]}?\"* "
                f"or *\"Compare performance across categories.\"* "
            ),
            "evidence": {},
        }

    # Apply any category value filters detected in the question
    working_df = df.copy()
    applied_filters: list[str] = []
    for f_col, f_val in filter_pairs:
        working_df = working_df[working_df[f_col].astype(str) == str(f_val)]
        applied_filters.append(f"{f_col} = '{f_val}'")

    if working_df.empty:
        return {
            "in_scope": True,
            "direct_answer": f"No records matched filter(s): {', '.join(applied_filters)}.",
            "evidence": {"filters": applied_filters},
        }

    filter_note = f" (filtered by {', '.join(applied_filters)})" if applied_filters else ""

    # 1. Missing values / Data quality question
    if any(w in q_lower for w in ["missing", "null", "empty", "duplicate", "quality"]):
        missing_by_col = {
            str(col): int(working_df[col].isna().sum())
            for col in working_df.columns
            if working_df[col].isna().sum() > 0
        }
        dup_count = int(working_df.duplicated().sum())
        total_missing = sum(missing_by_col.values())
        if total_missing == 0 and dup_count == 0:
            answer = f"The dataset{filter_note} has **0 missing values** and **0 duplicate rows** across {len(working_df):,} records."
        else:
            top_missing = sorted(missing_by_col.items(), key=lambda x: x[1], reverse=True)[:8]
            details = ", ".join(f"{c}: {n:,}" for c, n in top_missing) or "None"
            answer = (
                f"Across {len(working_df):,} rows{filter_note}, there are **{total_missing:,} missing cells** "
                f"and **{dup_count:,} duplicate rows**.\n\n"
                f"**Columns with missing values:** {details}"
            )
        return {"in_scope": True, "direct_answer": answer, "evidence": {"missing_by_col": missing_by_col, "duplicates": dup_count}}

    # 2. Correlation question
    if any(w in q_lower for w in ["correlat", "relationship between"]):
        num_df = working_df.select_dtypes(include="number")
        if num_df.shape[1] < 2:
            return {
                "in_scope": True,
                "direct_answer": "At least 2 numeric columns are needed to calculate correlations, and this dataset has fewer than 2.",
                "evidence": {},
            }
        corr = num_df.corr()
        target_col = _pick_primary_numeric_column(working_df, mentioned_cols, metric_column)
        pairs = []
        cols = list(corr.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr.iloc[i, j]
                if pd.notna(val):
                    if target_col and target_col not in (cols[i], cols[j]) and target_col in mentioned_cols:
                        continue
                    pairs.append((str(cols[i]), str(cols[j]), round(float(val), 3)))
        pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        lines = [f"- **{a} ↔ {b}**: correlation = `{v}`" for a, b, v in pairs[:6]]
        answer = (
            f"Top numeric correlations in your dataset{filter_note} (correlation does not prove causation):\n\n"
            + ("\n".join(lines) if lines else "No significant correlations found.")
        )
        return {"in_scope": True, "direct_answer": answer, "evidence": {"top_correlations": pairs[:6]}}

    # 3. Record count / How many question without numeric metric
    agg = _detect_aggregation(q_lower)
    num_col = _pick_primary_numeric_column(working_df, mentioned_cols, metric_column)
    cat_col = _pick_primary_category_column(working_df, mentioned_cols)

    # Check if user explicitly asked for top/bottom/by-group comparison
    asks_grouping = any(
        w in q_lower
        for w in ["by ", "per ", "each ", "across ", "which ", "top ", "bottom ", "highest", "lowest", "compare", "best", "worst"]
    )

    if agg == "count" and not (num_col and num_col in mentioned_cols):
        if cat_col:
            counts = working_df[cat_col].astype(str).value_counts().head(10)
            lines = [f"- **{k}**: {int(v):,} records" for k, v in counts.items()]
            answer = (
                f"Total matching records{filter_note}: **{len(working_df):,}**.\n\n"
                f"**Breakdown by {cat_col}:**\n" + "\n".join(lines)
            )
            return {"in_scope": True, "direct_answer": answer, "evidence": {"counts": counts.to_dict()}}
        return {
            "in_scope": True,
            "direct_answer": f"There are **{len(working_df):,} records** matching your criteria{filter_note}.",
            "evidence": {"row_count": int(len(working_df))},
        }

    # 4. Grouped comparison (e.g., "Sales by Category", "Which region has highest profit?")
    if asks_grouping and cat_col and num_col:
        grouped = (
            working_df.groupby(cat_col, dropna=False)[num_col]
            .agg(["count", "sum", "mean", "min", "max"])
            .reset_index()
        )
        sort_col = "mean" if agg == "mean" else ("max" if agg == "max" else ("min" if agg == "min" else "sum"))
        ascending = any(w in q_lower for w in ["lowest", "worst", "bottom", "smallest", "minimum"])
        grouped = grouped.sort_values(by=sort_col, ascending=ascending).head(8)

        top_row = grouped.iloc[0]
        metric_label = "average" if sort_col == "mean" else ("total" if sort_col == "sum" else sort_col)
        lines = [
            f"- **{row[cat_col]}**: {metric_label} = `{row[sort_col]:,.2f}` (sum: {row['sum']:,.2f}, avg: {row['mean']:,.2f}, n={int(row['count']):,})"
            for _, row in grouped.iterrows()
        ]
        answer = (
            f"Based on your dataset{filter_note}, **{top_row[cat_col]}** ranks #1 for {'lowest' if ascending else 'highest'} "
            f"{metric_label} **{num_col}** at **`{top_row[sort_col]:,.2f}`**.\n\n"
            f"**{num_col} by {cat_col}:**\n" + "\n".join(lines)
        )
        return {"in_scope": True, "direct_answer": answer, "evidence": {"grouped": grouped.to_dict(orient="records")}}

    # 5. Single mentioned column deep-dive
    if len(mentioned_cols) == 1:
        col = mentioned_cols[0]
        s = working_df[col]
        if pd.api.types.is_numeric_dtype(s):
            clean_s = s.dropna()
            if clean_s.empty:
                return {"in_scope": True, "direct_answer": f"Column '{col}' has no non-null numeric values.", "evidence": {}}
            answer = (
                f"**{col}** summary across {len(clean_s):,} records{filter_note}:\n"
                f"- **Total (Sum):** `{clean_s.sum():,.2f}`\n"
                f"- **Average (Mean):** `{clean_s.mean():,.2f}`\n"
                f"- **Median:** `{clean_s.median():,.2f}`\n"
                f"- **Min / Max:** `{clean_s.min():,.2f}` to `{clean_s.max():,.2f}`"
            )
            return {"in_scope": True, "direct_answer": answer, "evidence": {"column": col}}
        else:
            vc = s.dropna().astype(str).value_counts().head(8)
            lines = [f"- **{k}**: {int(v):,}" for k, v in vc.items()]
            answer = (
                f"**{col}** has **{s.nunique():,}** unique values across {len(working_df):,} records{filter_note}.\n\n"
                f"**Top values:**\n" + "\n".join(lines)
            )
            return {"in_scope": True, "direct_answer": answer, "evidence": {"value_counts": vc.to_dict()}}

    # 6. General dataset overview / summary answer
    num_cols = [
        str(c) for c in working_df.select_dtypes(include="number").columns
        if "id" not in str(c).lower()
    ][:4]
    metric_lines = []
    for col in num_cols:
        s = working_df[col].dropna()
        if not s.empty:
            metric_lines.append(
                f"- **{col}**: Total = `{s.sum():,.2f}`, Average = `{s.mean():,.2f}`, Range = `{s.min():,.2f}` – `{s.max():,.2f}`"
            )

    cat_summary = ""
    if cat_col:
        top_cat = working_df[cat_col].dropna().astype(str).value_counts().head(3)
        if not top_cat.empty:
            cat_summary = f"\n\n**Top {cat_col} segments:** " + ", ".join(
                f"{k} ({int(v):,})" for k, v in top_cat.items()
            )

    answer = (
        f"Here is a direct summary from your active dataset{filter_note} "
        f"(**{len(working_df):,} rows × {len(working_df.columns)} columns**):\n\n"
        + ("\n".join(metric_lines) if metric_lines else "No continuous numeric columns found.")
        + cat_summary
    )
    return {"in_scope": True, "direct_answer": answer, "evidence": {"rows": int(len(working_df))}}
