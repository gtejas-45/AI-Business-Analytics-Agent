
from pathlib import Path
from datetime import date, datetime
import math

import numpy as np
import pandas as pd

from backend.agents.tool_calling import ask_with_tools
from backend.data_engine.profiling import profile_dataset
from backend.data_engine.eda import run_eda
from backend.data_engine.kpi_engine import run_kpi_engine


# --------------------------------------------------
# STEP 1: CONVERT RESULTS INTO JSON-SAFE DATA
# --------------------------------------------------

def make_json_safe(value):

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, set)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, pd.DataFrame):
        return make_json_safe(
            value.to_dict(orient="records")
        )

    if isinstance(value, pd.Series):
        return make_json_safe(value.to_dict())

    if isinstance(value, np.ndarray):
        return make_json_safe(value.tolist())

    if isinstance(value, np.generic):
        return make_json_safe(value.item())

    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()

    if isinstance(value, Path):
        return str(value)

    if value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


# --------------------------------------------------
# STEP 2: PREPARE PROFILE SUMMARY
# --------------------------------------------------

def prepare_profile_summary(profile_report):

    summary = {
        "dataset_overview": profile_report.get(
            "dataset_overview", {}
        ),

        "data_quality": profile_report.get(
            "data_quality", {}
        ),

        "column_profiles": profile_report.get(
            "column_profiles", []
        ),

        "numerical_summary": profile_report.get(
            "numerical_summary", {}
        ),

        "categorical_summary": profile_report.get(
            "categorical_summary", {}
        ),

        "constant_columns": profile_report.get(
            "constant_columns", []
        )
    }

    return make_json_safe(summary)


# --------------------------------------------------
# STEP 3: NORMALIZE GEMINI RESPONSE
# --------------------------------------------------

def extract_answer_text(answer):

    if isinstance(answer, str):
        return answer

    if isinstance(answer, list):

        text_parts = []

        for item in answer:

            if isinstance(item, dict):
                if item.get("type") == "text":
                    text_parts.append(item.get("text", ""))

            elif isinstance(item, str):
                text_parts.append(item)

        return "\n".join(text_parts)

    if isinstance(answer, dict):
        return str(answer)

    return str(answer)


# --------------------------------------------------
# STEP 4: MAIN DATA ANALYST AGENT
# --------------------------------------------------

def run_data_analyst_agent(
    question,
    df,
    use_gemini=False,
    semantic_mapping=None,
    group_columns=None,
    metric_columns=None,
    aggregation="sum",
    date_column=None,
    period_metric=None,
    period_frequency="MS",
    output_dir=None
):

    print("\n========== DATA ANALYST AGENT ==========")

    # Validate question.
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Please provide a valid business question.")

    # Validate dataset.
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if len(df.columns) == 0:
        raise ValueError("Dataset has no columns.")

    print(f"Dataset rows: {df.shape[0]}")
    print(f"Dataset columns: {df.shape[1]}")
    print(f"User question: {question}")

    # Default KPI arguments.
    if semantic_mapping is None:
        semantic_mapping = {}

    if group_columns is None:
        group_columns = []

    if metric_columns is None:
        metric_columns = []

    if group_columns and not metric_columns:
        raise ValueError(
            "Provide metric_columns when using group_columns."
        )

    if bool(date_column) != bool(period_metric):
        raise ValueError(
            "Provide both date_column and period_metric "
            "for period comparison."
        )

    agent_output = {
        "agent": "Data Analyst Agent",
        "status": "running",
        "question": question,

        "dataset_overview": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1])
        },

        "module_status": {
            "profiling": "pending",
            "eda": "pending",
            "kpi": "pending",
            "gemini": "disabled"
        },

        "profile_report": {},
        "eda_report": {},
        "kpi_report": {},
        "gemini_analysis": None,

        "errors": [],
        "warnings": []
    }

    # --------------------------------------------------
    # MODULE 2: DATA PROFILING
    # --------------------------------------------------

    try:

        print("\nRunning Module 2: Data Profiling...")

        profile_report = profile_dataset(df)

        agent_output["profile_report"] = (
            prepare_profile_summary(profile_report)
        )

        agent_output["module_status"]["profiling"] = "success"

        print("Data profiling completed successfully.")

    except Exception as error:

        agent_output["module_status"]["profiling"] = "failed"

        agent_output["errors"].append({
            "module": "Data Profiling",
            "error": str(error)
        })

        print("Data profiling failed:", error)

    # --------------------------------------------------
    # MODULE 4: EXPLORATORY DATA ANALYSIS
    # --------------------------------------------------

    try:

        print("\nRunning Module 4: EDA Engine...")

        eda_report = run_eda(
            df,
            output_dir=output_dir
        )

        agent_output["eda_report"] = make_json_safe(
            eda_report
        )

        agent_output["module_status"]["eda"] = "success"

        print("EDA completed successfully.")

        print(
            "Generated charts:",
            len(eda_report.get("generated_charts", []))
        )

    except Exception as error:

        agent_output["module_status"]["eda"] = "failed"

        agent_output["errors"].append({
            "module": "EDA Engine",
            "error": str(error)
        })

        print("EDA failed:", error)

    # --------------------------------------------------
    # MODULE 5: BUSINESS KPI ENGINE
    # --------------------------------------------------

    try:

        print("\nRunning Module 5: KPI Engine...")

        kpi_report = run_kpi_engine(
            df,
            semantic_mapping=semantic_mapping,
            group_columns=group_columns,
            metric_columns=metric_columns,
            aggregation=aggregation,
            date_column=date_column,
            period_metric=period_metric,
            period_frequency=period_frequency
        )

        agent_output["kpi_report"] = make_json_safe(
            kpi_report
        )

        agent_output["module_status"]["kpi"] = "success"

        print("KPI analysis completed successfully.")

    except Exception as error:

        agent_output["module_status"]["kpi"] = "failed"

        agent_output["errors"].append({
            "module": "KPI Engine",
            "error": str(error)
        })

        print("KPI analysis failed:", error)

    # --------------------------------------------------
    # OPTIONAL: GEMINI BUSINESS ANALYSIS
    # --------------------------------------------------

    if use_gemini:

        try:

            print("\nRunning Gemini Business Analysis...")

            gemini_result = ask_with_tools(
                question,
                df,
                max_tool_rounds=8
            )

            agent_output["gemini_analysis"] = {
                "answer": extract_answer_text(
                    gemini_result.get("answer", "")
                ),

                "tools_executed": make_json_safe(
                    gemini_result.get("tools_executed", [])
                )
            }

            agent_output["module_status"]["gemini"] = "success"

            print("Gemini analysis completed successfully.")

        except Exception as error:

            agent_output["module_status"]["gemini"] = "unavailable"

            agent_output["warnings"].append({
                "module": "Gemini Analysis",
                "message": str(error)
            })

            print("Gemini analysis unavailable:", error)

    # --------------------------------------------------
    # FINAL STATUS
    # --------------------------------------------------

    core_modules = [
        "profiling",
        "eda",
        "kpi"
    ]

    if all(
        agent_output["module_status"][module] == "success"
        for module in core_modules
    ):
        agent_output["status"] = "success"

    else:
        agent_output["status"] = "partial"

    print("\n========== DATA ANALYST AGENT RESULT ==========")

    print("Status:", agent_output["status"])
    print("Module status:", agent_output["module_status"])

    if agent_output["errors"]:
        print("\nErrors:")
        for error in agent_output["errors"]:
            print(error)

    if agent_output["warnings"]:
        print("\nWarnings:")
        for warning in agent_output["warnings"]:
            print(warning)

    return make_json_safe(agent_output)
