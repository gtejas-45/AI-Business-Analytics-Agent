
def format_business_response(state):
    """
    Assemble all specialist agent outputs into a clear, direct-answer-first response.
    Prioritizes the direct dataset-grounded answer so the chatbot displays it immediately.
    """

    question = state.get("question", "")

    executed = state.get("executed_agents", [])

    errors = state.get("errors", [])

    sections = []

    # ---------------------------------------------
    # 0. Direct Answer First (Dataset-Grounded Q&A)
    # ---------------------------------------------
    tool_result = state.get("tool_calling_result")
    analyst = state.get("data_analyst_result")
    sql_result = state.get("sql_result")

    direct_answer_text = None
    if isinstance(tool_result, dict) and tool_result.get("answer"):
        direct_answer_text = str(tool_result["answer"])
    elif isinstance(analyst, dict):
        llm_note = (analyst.get("gemini_analysis") or {}).get("answer") or analyst.get("llm_answer")
        if llm_note:
            direct_answer_text = str(llm_note)
    elif isinstance(sql_result, dict) and sql_result.get("answer"):
        direct_answer_text = str(sql_result["answer"])

    if direct_answer_text:
        sections.append("## Direct Answer")
        sections.append("")
        sections.append(direct_answer_text)
        if isinstance(tool_result, dict) and tool_result.get("fallback_reason"):
            sections.append("")
            sections.append(f"> *Note: {tool_result['fallback_reason']}*")
        sections.append("")

    sections.append("---")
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

    if analyst:

        sections.append("## 2. Data Analyst Results")
        sections.append("")

        profile = analyst.get("profile_report") or analyst.get("profile") or {}
        overview = profile.get("dataset_overview") or {}
        dq = profile.get("data_quality") or {}
        kpis = (analyst.get("kpi_report") or analyst.get("kpis") or {}).get("business_kpis") or {}

        if overview:
            rows_val = overview.get("total_rows") or overview.get("rows", "—")
            cols_val = overview.get("total_columns") or overview.get("columns", "—")
            sections.append(
                f"- Dataset Size: {rows_val} rows, "
                f"{cols_val} columns"
            )
        if dq:
            sections.append(
                f"- Data Quality: {dq.get('missing_percentage', 0)}% missing values, "
                f"{dq.get('duplicate_rows', 0)} duplicate rows"
            )
        for k, v in list(kpis.items())[:5]:
            if not isinstance(v, (dict, list)):
                label = str(k).replace("_", " ").title()
                val_str = f"{v:,.2f}" if isinstance(v, (int, float)) else str(v)
                sections.append(f"- {label}: {val_str}")

        llm_note = (analyst.get("gemini_analysis") or {}).get("answer") or analyst.get("llm_answer")
        if llm_note:
            sections.append("")
            sections.append(str(llm_note))

        sections.append("")

    # ---------------------------------------------
    # Tool Calling (skip duplicate if already displayed at top)
    # ---------------------------------------------

    if tool_result and not direct_answer_text:

        sections.append("## 3. Tool Calling Results")
        sections.append("")

        answer = tool_result.get("answer")

        if answer is not None:
            sections.append(str(answer))
        else:
            sections.append(str(tool_result))

        sections.append("")

    # ---------------------------------------------
    # SQL Agent
    # ---------------------------------------------

    if sql_result:

        sections.append("## 4. SQL Agent Results")
        sections.append("")

        if isinstance(sql_result, dict):
            if sql_result.get("answer"):
                sections.append(str(sql_result["answer"]))
            elif sql_result.get("sql_query"):
                sections.append(f"Executed SQL: `{sql_result['sql_query']}`")
                rows = sql_result.get("rows") or []
                sections.append(f"Rows returned: {len(rows)}")
            else:
                sections.append(str(sql_result))
        else:
            sections.append(str(sql_result))
        sections.append("")

    # ---------------------------------------------
    # ML Prediction
    # ---------------------------------------------

    ml_result = state.get("ml_prediction_result")

    if ml_result:

        sections.append("## 5. ML Prediction Results")
        sections.append("")

        if isinstance(ml_result, dict):
            status_ml = ml_result.get("status")
            if status_ml == "success":
                sections.append(
                    f"- Target Column: {ml_result.get('target_column')} "
                    f"({ml_result.get('task_type')})"
                )
                sections.append(f"- Model Used: {ml_result.get('model_name')}")
                metrics = ml_result.get("metrics") or {}
                for mk, mv in metrics.items():
                    if not isinstance(mv, (dict, list)):
                        sections.append(
                            f"- {mk.replace('_', ' ').title()}: {mv}"
                        )
            elif ml_result.get("message"):
                sections.append(str(ml_result["message"]))
            else:
                sections.append(str(ml_result))
        else:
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
