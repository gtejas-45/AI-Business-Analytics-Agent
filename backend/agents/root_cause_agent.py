
import json
import numpy as np
import pandas as pd


def run_root_cause_agent(
    question,
    df,
    metric_column,
    group_columns=None,
    date_column=None,
    frequency="MS",
    use_llm=False
):
    """
    Analyze possible reasons behind changes in a business metric.

    Python performs all calculations.
    The optional LLM only explains the calculated evidence.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if metric_column not in df.columns:
        raise ValueError(
            f"Metric column '{metric_column}' does not exist."
        )

    if not pd.api.types.is_numeric_dtype(df[metric_column]):
        raise ValueError(
            f"Metric column '{metric_column}' must be numeric."
        )

    group_columns = group_columns or []

    for column in group_columns:
        if column not in df.columns:
            raise ValueError(
                f"Group column '{column}' does not exist."
            )

    if date_column and date_column not in df.columns:
        raise ValueError(
            f"Date column '{date_column}' does not exist."
        )

    working_df = df.copy()

    working_df[metric_column] = pd.to_numeric(
        working_df[metric_column],
        errors="coerce"
    )

    working_df = working_df.dropna(
        subset=[metric_column]
    )

    if working_df.empty:
        raise ValueError("No valid numeric metric values found.")

    metric_values = working_df[metric_column]

    # -------------------------------------------------
    # 1. Overall metric summary
    # -------------------------------------------------

    summary = {
        "count": int(metric_values.count()),
        "total": float(metric_values.sum()),
        "mean": float(metric_values.mean()),
        "median": float(metric_values.median()),
        "minimum": float(metric_values.min()),
        "maximum": float(metric_values.max()),
        "standard_deviation": float(
            metric_values.std()
        ) if len(metric_values) > 1 else 0.0
    }

    # -------------------------------------------------
    # 2. Group-level metric comparison
    # -------------------------------------------------

    group_comparisons = []

    for group_column in group_columns:

        grouped = (
            working_df
            .groupby(group_column, dropna=False)[metric_column]
            .agg(["count", "sum", "mean", "median"])
            .reset_index()
        )

        grouped = grouped.sort_values(
            by="sum",
            ascending=False
        )

        for _, row in grouped.iterrows():

            group_comparisons.append({
                "group_column": group_column,
                "group_value": str(row[group_column]),
                "count": int(row["count"]),
                "total": float(row["sum"]),
                "mean": float(row["mean"]),
                "median": float(row["median"])
            })

    # -------------------------------------------------
    # 3. Time-based trend analysis
    # -------------------------------------------------

    time_trend = []

    if date_column:

        working_df[date_column] = pd.to_datetime(
            working_df[date_column],
            errors="coerce"
        )

        date_df = working_df.dropna(
            subset=[date_column]
        )

        if not date_df.empty:

            trend = (
                date_df
                .set_index(date_column)[metric_column]
                .resample(frequency)
                .agg(["sum", "mean", "count"])
                .dropna(how="all")
                .reset_index()
            )

            for _, row in trend.iterrows():

                time_trend.append({
                    "period": row[date_column].strftime(
                        "%Y-%m-%d"
                    ),
                    "total": float(row["sum"]),
                    "mean": float(row["mean"]),
                    "count": int(row["count"])
                })

    # -------------------------------------------------
    # 4. Correlation analysis
    # -------------------------------------------------

    numeric_df = working_df.select_dtypes(
        include=np.number
    )

    correlations = []

    if len(numeric_df.columns) > 1:

        correlation_matrix = numeric_df.corr(
            numeric_only=True
        )

        for column in correlation_matrix.columns:

            if column == metric_column:
                continue

            correlation_value = correlation_matrix.loc[
                metric_column, column
            ]

            if pd.notna(correlation_value):

                correlations.append({
                    "column": column,
                    "correlation": float(
                        correlation_value
                    )
                })

        correlations.sort(
            key=lambda item: abs(item["correlation"]),
            reverse=True
        )

    # -------------------------------------------------
    # 5. Unusual metric values
    # -------------------------------------------------

    q1 = metric_values.quantile(0.25)
    q3 = metric_values.quantile(0.75)

    iqr = q3 - q1

    lower_bound = q1 - (1.5 * iqr)
    upper_bound = q3 + (1.5 * iqr)

    unusual_rows = working_df[
        (working_df[metric_column] < lower_bound)
        | (working_df[metric_column] > upper_bound)
    ]

    anomalies = {
        "method": "IQR",
        "lower_bound": float(lower_bound),
        "upper_bound": float(upper_bound),
        "count": int(len(unusual_rows)),
        "percentage": float(
            len(unusual_rows) / len(working_df) * 100
        ),
        "sample_values": [
            float(value)
            for value in unusual_rows[metric_column].head(10)
        ]
    }

    # -------------------------------------------------
    # 6. Evidence-based observations
    # -------------------------------------------------

    observations = []

    observations.append(
        f"Total {metric_column}: {summary['total']:.2f}"
    )

    observations.append(
        f"Average {metric_column}: {summary['mean']:.2f}"
    )

    if group_comparisons:

        for group_column in group_columns:

            current_groups = [
                item for item in group_comparisons
                if item["group_column"] == group_column
            ]

            if current_groups:

                highest = max(
                    current_groups,
                    key=lambda item: item["total"]
                )

                lowest = min(
                    current_groups,
                    key=lambda item: item["total"]
                )

                observations.append(
                    f"For {group_column}, highest total is "
                    f"{highest['group_value']} "
                    f"({highest['total']:.2f})."
                )

                observations.append(
                    f"For {group_column}, lowest total is "
                    f"{lowest['group_value']} "
                    f"({lowest['total']:.2f})."
                )

    if time_trend:

        if len(time_trend) >= 2:

            first_value = time_trend[0]["total"]
            last_value = time_trend[-1]["total"]

            change = last_value - first_value

            observations.append(
                f"Metric change between first and last "
                f"period: {change:.2f}."
            )

    observations.append(
        f"Detected {anomalies['count']} unusual metric values "
        f"using the IQR method."
    )

    # -------------------------------------------------
    # 7. Optional LLM explanation
    # -------------------------------------------------

    llm_explanation = None

    if use_llm:

        evidence = {
            "question": question,
            "metric_column": metric_column,
            "summary": summary,
            "group_comparisons": group_comparisons,
            "time_trend": time_trend,
            "correlations": correlations,
            "anomalies": anomalies,
            "observations": observations
        }

        prompt = f"""
You are an evidence-based business root cause analyst.

Analyze the following calculated evidence.

Rules:
1. Do not invent numbers.
2. Do not invent dataset columns or categories.
3. Clearly separate observed facts from possible explanations.
4. Correlation does not prove causation.
5. Do not claim that an event caused a result without evidence.
6. Mention limitations and recommend what additional data
   would help verify possible causes.

Return:
- Main findings
- Possible explanations (clearly labelled as hypotheses)
- Business risks
- Recommended investigations

Evidence:
{json.dumps(evidence, indent=2)}
"""

        from backend.agents.llm_client import invoke_llm_safe

        ok, content, meta = invoke_llm_safe(prompt, expect_json=False)
        if ok and content:
            llm_explanation = content
        else:
            llm_explanation = meta.get(
                "reason",
                "LLM explanation unavailable — showing Python statistical findings.",
            )

    # -------------------------------------------------
    # 8. Final result
    # -------------------------------------------------

    return {
        "status": "success",
        "question": question,
        "metric_column": metric_column,
        "summary": summary,
        "group_comparisons": group_comparisons,
        "time_trend": time_trend,
        "correlations": correlations,
        "anomalies": anomalies,
        "observations": observations,
        "llm_explanation": llm_explanation,
        "limitations": [
            "Descriptive comparisons do not prove causation.",
            "Correlation does not prove causation.",
            "Unusual values require business investigation."
        ]
    }
