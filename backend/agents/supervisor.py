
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
        "statistics", "summary", "trend"
    ]

    if contains(analytics_words):
        selected.append("data_analyst")

    # Tool calling
    tool_words = [
        "which category", "which region",
        "find the highest", "find the lowest",
        "calculate", "how many", "show me",
        "what is the total", "compare"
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
        "risk", "correlation"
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
        "recommend", "recommendation",
        "decision", "action plan",
        "improve", "strategy",
        "business impact", "what should"
    ]

    if contains(decision_words):
        selected.append("decision_support")

    # General analytical request
    if not selected and contains(
        ["help", "explain", "business", "question"]
    ):
        selected.append("data_analyst")

    # Remove duplicates while preserving order.
    selected = list(dict.fromkeys(selected))

    return selected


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
