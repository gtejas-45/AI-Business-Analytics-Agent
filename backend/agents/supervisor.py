
import pandas as pd


def select_agents(question):

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    q = question.lower()

    selected = []

    def contains(words):
        return any(word in q for word in words)

    # Data analysis
    analytics_words = [
        "analyze", "analysis", "dataset", "data",
        "sales", "profit", "revenue", "average",
        "total", "highest", "lowest", "compare",
        "comparison", "category", "region",
        "statistics", "summary", "trend", "kpi",
        "overview", "performance", "insight", "insights"
    ]

    if contains(analytics_words):
        selected.append("data_analyst")

    # Tool calling
    tool_words = [
        "which category", "which region",
        "find the highest", "find the lowest",
        "calculate", "how many", "show me",
        "what is the total", "compare", "top ",
        "bottom ", "average of", "sum of"
    ]

    if contains(tool_words):
        selected.append("tool_calling")

    # SQL Agent
    sql_words = [
        "database", "sql", "stored datasets",
        "analysis history", "database records",
        "postgresql", "stored analyses"
    ]

    if contains(sql_words):
        selected.append("sql")

    # ML prediction
    ml_words = [
        "predict", "prediction", "forecast",
        "machine learning", "train a model",
        "train model", "classification",
        "regression", "future sales"
    ]

    if contains(ml_words):
        selected.append("ml_prediction")

    # Root cause analysis
    root_cause_words = [
        "root cause", "why did", "why is",
        "why are", "reason for", "reason behind",
        "decline", "decrease", "drop",
        "unusual", "anomaly", "anomalies",
        "risk", "correlation", "driver", "drivers"
    ]

    if contains(root_cause_words):
        selected.append("root_cause")

    # Visualization
    visualization_words = [
        "chart", "charts", "plot", "plots",
        "visualization", "visualize",
        "graph", "dashboard", "heatmap"
    ]

    if contains(visualization_words):
        selected.append("visualization")

    # Decision support
    decision_words = [
        "recommend", "recommendation", "recommendations",
        "decision", "action plan",
        "improve", "strategy",
        "business impact", "what should", "next step"
    ]

    if contains(decision_words):
        selected.append("decision_support")

    # General or follow-up analytical request
    if not selected and contains(
        [
            "help", "explain", "business", "question",
            "follow up", "previous", "earlier", "based on",
            "more detail", "elaborate", "summarize"
        ]
    ):
        selected.append("data_analyst")

    # Fallback: ensure any unknown-dataset or natural-language question routes to data_analyst
    # so the user always receives a direct, dataset-grounded answer instead of an empty failure.
    if not selected:
        selected.append("data_analyst")

    # Remove duplicates while preserving order.
    selected = list(dict.fromkeys(selected))

    return selected


# Automatically detect metric, target, group, and date columns mentioned in the user's question
def auto_detect_columns(question: str, df: pd.DataFrame, selected_agents: list[str]) -> dict:
    if df is None or df.empty or not question:
        return {}

    q_lower = question.lower()
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category", "bool", "string"]).columns.tolist()

    detected = {}

    # Check longest column names first so partial matches don't shadow full names
    sorted_cols = sorted(df.columns.tolist(), key=lambda c: len(str(c)), reverse=True)
    mentioned_numeric = [c for c in sorted_cols if c in numeric_cols and str(c).lower() in q_lower]
    mentioned_categorical = [c for c in sorted_cols if c in categorical_cols and str(c).lower() in q_lower]
    mentioned_any = [c for c in sorted_cols if str(c).lower() in q_lower]

    # Pick focus metric and group columns for root_cause_agent.py
    if "root_cause" in selected_agents:
        if mentioned_numeric:
            detected["metric_column"] = mentioned_numeric[0]
        elif numeric_cols:
            # Prefer business metric names over ID or zip columns
            preferred = ["profit", "sales", "revenue", "amount", "salary", "price", "cost"]
            match = next(
                (c for pref in preferred for c in numeric_cols if pref in str(c).lower()),
                None,
            )
            if not match:
                non_id = [c for c in numeric_cols if "id" not in str(c).lower() and "code" not in str(c).lower()]
                match = non_id[0] if non_id else numeric_cols[0]
            detected["metric_column"] = match

        if mentioned_categorical:
            detected["group_columns"] = mentioned_categorical[:3]
        else:
            # Pick up to 2 useful category columns for group-level comparison
            useful_cats = [
                c for c in categorical_cols
                if 2 <= df[c].nunique(dropna=True) <= 25
                and not any(w in str(c).lower() for w in ["date", "time", "id", "name"])
            ]
            if useful_cats:
                detected["group_columns"] = useful_cats[:2]

    # Pick target column for ml_prediction_agent.py if mentioned in the question
    if "ml_prediction" in selected_agents and mentioned_any:
        detected["target_column"] = mentioned_any[0]

    # Find the first valid date column for time-series trend checks
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]) or any(
            w in str(col).lower() for w in ["date", "timestamp"]
        ):
            parsed = pd.to_datetime(df[col].dropna().head(20), errors="coerce")
            if parsed.notna().mean() >= 0.7:
                detected["date_column"] = col
                break

    return detected


def supervisor_node(state):

    question = state.get("question", "")

    selected_agents = select_agents(question)

    print("\n========== SUPERVISOR ==========")
    print("Question:", question)
    print("Selected agents:", selected_agents)

    return {
        "selected_agents": selected_agents,
        "route": "analytics" if selected_agents else "general"
    }
