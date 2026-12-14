
def format_business_response(state):

    question = state.get("question", "")

    executed = state.get("executed_agents", [])

    errors = state.get("errors", [])

    sections = []

    sections.append("# AI Business Analyst Report")
    sections.append("")
    sections.append(f"**Question:** {question}")
    sections.append("")

    sections.append("## 1. Agent Execution Summary")
    sections.append("")

    if executed:

        for agent in executed:
            sections.append(f"- {agent.replace('_', ' ').title()}")

    else:

        sections.append("No specialist agents completed.")

    sections.append("")

    # ---------------------------------------------
    # Data Analyst
    # ---------------------------------------------

    analyst = state.get("data_analyst_result")

    if analyst:

        sections.append("## 2. Data Analyst Results")
        sections.append("")

        sections.append(
            "Data analysis was executed. "
            "See the structured result for profiling, EDA, and KPIs."
        )

        sections.append("")

    # ---------------------------------------------
    # Tool Calling
    # ---------------------------------------------

    tool_result = state.get("tool_calling_result")

    if tool_result:

        sections.append("## 3. Tool Calling Results")
        sections.append("")

        answer = tool_result.get("answer")

        if answer is not None:
            sections.append(str(answer))
        else:
            sections.append(str(tool_result))

        sections.append("")

    # ---------------------------------------------
    # SQL
    # ---------------------------------------------

    sql_result = state.get("sql_result")

    if sql_result:

        sections.append("## 4. SQL Agent Results")
        sections.append("")

        sections.append(str(sql_result))
        sections.append("")

    # ---------------------------------------------
    # ML Prediction
    # ---------------------------------------------

    ml_result = state.get("ml_prediction_result")

    if ml_result:

        sections.append("## 5. ML Prediction Results")
        sections.append("")

        sections.append(str(ml_result))
        sections.append("")

    # ---------------------------------------------
    # Root Cause
    # ---------------------------------------------

    root_result = state.get("root_cause_result")

    if root_result:

        sections.append("## 6. Root Cause Analysis")
        sections.append("")

        for observation in root_result.get(
            "observations", []
        ):

            sections.append(f"- {observation}")

        if root_result.get("llm_explanation"):

            sections.append("")
            sections.append(
                root_result["llm_explanation"]
            )

        sections.append("")

    # ---------------------------------------------
    # Visualization
    # ---------------------------------------------

    visualization = state.get("visualization_result")

    if visualization:

        sections.append("## 7. Generated Visualizations")
        sections.append("")

        sections.append(
            f"Total charts: {visualization.get('total_charts', 0)}"
        )

        for chart in visualization.get("charts", []):

            sections.append(
                f"- {chart['chart_name']}: {chart['file_path']}"
            )

        sections.append("")

    # ---------------------------------------------
    # Decision Support
    # ---------------------------------------------

    decision = state.get("decision_support_result")

    if decision:

        sections.append("## 8. Business Recommendations")
        sections.append("")

        for item in decision.get("recommendations", []):

            sections.append(
                f"- **{item.get('priority', 'Unspecified')}**: "
                f"{item.get('action', '')}"
            )

        sections.append("")
        sections.append("## 9. Business Risks")
        sections.append("")

        for item in decision.get("risks", []):

            sections.append(
                f"- {item.get('risk', '')}"
            )

        if decision.get("llm_explanation"):

            sections.append("")
            sections.append("## Additional AI Explanation")
            sections.append("")
            sections.append(
                str(decision["llm_explanation"])
            )

    # ---------------------------------------------
    # Errors and limitations
    # ---------------------------------------------

    if errors:

        sections.append("")
        sections.append("## Agent Execution Errors")
        sections.append("")

        for error in errors:

            sections.append(
                f"- {error['agent']}: {error['error']}"
            )

    if executed and errors:
        status = "partial"
    elif executed:
        status = "success"
    else:
        status = "failed"

    return {
        "status": status,
        "question": question,
        "final_answer": "\n".join(sections),
        "executed_agents": executed,
        "errors": errors
    }
