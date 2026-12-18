
import pandas as pd

from backend.agents.data_analyst_agent import (
    run_data_analyst_agent
)

from backend.agents.dataset_qa import (
    answer_question_from_dataset
)

from backend.agents.tool_calling import (
    ask_with_tools
)

from backend.agents.sql_agent import (
    run_sql_agent
)

from backend.agents.ml_prediction_agent import (
    run_ml_prediction_agent
)

from backend.agents.root_cause_agent import (
    run_root_cause_agent
)

from backend.agents.visualization_agent import (
    run_visualization_agent
)


def record_execution(state, agent_name):

    executed = list(state.get("executed_agents", []))

    if agent_name not in executed:
        executed.append(agent_name)

    return executed


def record_error(state, agent_name, error):

    errors = list(state.get("errors", []))

    errors.append({
        "agent": agent_name,
        "error": str(error)
    })

    return errors


def run_specialist_agents(state, runtime):

    print("\n========== SPECIALIST AGENT EXECUTION ==========")

    question = state["question"]

    context = runtime.context

    df = context.get("dataset")

    enable_llm = context.get(
        "enable_llm_agents",
        False
    )

    semantic_mapping = context.get(
        "semantic_mapping"
    )

    selected = state.get("selected_agents", [])

    result = {}

    executed = list(state.get("executed_agents", []))
    skipped = list(state.get("skipped_agents", []))
    errors = list(state.get("errors", []))

    history = state.get("conversation_history") or []
    contextual_question = question
    if history:
        recent_turns = history[-3:]
        context_lines = [
            f"- Previous Q: {turn.get('question', '')}\n  Previous Summary: {str(turn.get('answer', ''))[:300]}"
            for turn in recent_turns
            if turn.get("question")
        ]
        if context_lines:
            contextual_question = (
                f"{question}\n\nPrevious conversation context:\n"
                + "\n".join(context_lines)
            )

    if df is not None and not isinstance(df, pd.DataFrame):

        raise TypeError("Dataset must be a pandas DataFrame.")

    # ------------------------------------------------
    # 1. DATA ANALYST AGENT
    # ------------------------------------------------

    if "data_analyst" in selected:

        if df is None:

            errors.append({
                "agent": "data_analyst",
                "error": "No dataset provided."
            })

        else:

            try:

                print("\nRunning Data Analyst Agent...")
                
                analyst_result = run_data_analyst_agent(
                question=contextual_question if enable_llm else question,
                df=df,
                use_gemini=enable_llm,
                semantic_mapping=semantic_mapping
                )

               

                result["data_analyst_result"] = analyst_result

                executed.append("data_analyst")

            except Exception as error:

                errors.append({
                    "agent": "data_analyst",
                    "error": str(error)
                })

    # ------------------------------------------------
    # 2. TOOL CALLING / DIRECT DATASET Q&A
    # ------------------------------------------------

    if "tool_calling" in selected:

        if df is None:

            errors.append({
                "agent": "tool_calling",
                "error": "No dataset provided."
            })

        elif not enable_llm:

            # Deterministic dataset Q&A engine answers directly without LLM
            try:
                qa_res = answer_question_from_dataset(
                    question=question,
                    df=df,
                    metric_column=state.get("metric_column"),
                )
                result["tool_calling_result"] = {
                    "question": question,
                    "answer": qa_res["direct_answer"],
                    "in_scope": qa_res["in_scope"],
                    "evidence": qa_res.get("evidence", {}),
                    "mode": "default_rules",
                    "status": "success",
                }
                executed.append("tool_calling")
            except Exception as error:
                skipped.append({
                    "agent": "tool_calling",
                    "reason": f"Direct Q&A fallback error: {error}"
                })

        else:

            try:

                print("\nRunning Tool Calling Agent...")

                tool_result = ask_with_tools(
                    question=contextual_question,
                    df=df
                )

                result["tool_calling_result"] = tool_result

                executed.append("tool_calling")

            except Exception as error:

                errors.append({
                    "agent": "tool_calling",
                    "error": str(error)
                })
    elif df is not None and "data_analyst" in selected:
        # Always attach a concise direct dataset answer when Data Analyst runs
        # without Tool Calling so the chatbot gives a clear, immediate response.
        try:
            qa_res = answer_question_from_dataset(
                question=question,
                df=df,
                metric_column=state.get("metric_column"),
            )
            result["tool_calling_result"] = {
                "question": question,
                "answer": qa_res["direct_answer"],
                "in_scope": qa_res["in_scope"],
                "evidence": qa_res.get("evidence", {}),
                "mode": "default_rules",
                "status": "success",
            }
        except Exception:
            pass

    # ------------------------------------------------
    # 3. SQL AGENT
    # ------------------------------------------------

    if "sql" in selected:

        if not enable_llm:

            print("SQL Agent skipped: LLM disabled.")
            skipped.append({
                "agent": "sql",
                "reason": "Enable LLM-powered agents to run natural language SQL queries."
            })

        else:

            try:

                print("\nRunning SQL Agent...")

                sql_result = run_sql_agent(
                    question=contextual_question
                )

                result["sql_result"] = sql_result

                executed.append("sql")

            except Exception as error:

                errors.append({
                    "agent": "sql",
                    "error": str(error)
                })

    # ------------------------------------------------
    # 4. ML PREDICTION AGENT
    # ------------------------------------------------

    if "ml_prediction" in selected:

        if df is None:

            errors.append({
                "agent": "ml_prediction",
                "error": "No dataset provided."
            })

        else:

            target_column = state.get("target_column")

            if not target_column:

                result["ml_prediction_result"] = {
                    "status": "input_required",
                    "message": (
                        "Please provide the target column "
                        "for prediction."
                    )
                }
                skipped.append({
                    "agent": "ml_prediction",
                    "reason": "Target column not specified. Select a target column or use the ML Predictions page."
                })

            else:

                try:

                    print("\nRunning ML Prediction Agent...")

                    prediction_result = run_ml_prediction_agent(
                        df=df,
                        dataset_id=state.get(
                            "dataset_id",
                            "workflow-dataset"
                        ),
                        target_column=target_column,
                        task_type=state.get("task_type"),
                        feature_columns=state.get(
                            "feature_columns"
                        ),
                        confirm_task=state.get(
                            "confirm_task",
                            False
                        )
                    )

                    result["ml_prediction_result"] = prediction_result

                    executed.append("ml_prediction")

                except Exception as error:

                    errors.append({
                        "agent": "ml_prediction",
                        "error": str(error)
                    })

    # ------------------------------------------------
    # 5. ROOT CAUSE AGENT
    # ------------------------------------------------

    if "root_cause" in selected:

        if df is None:

            errors.append({
                "agent": "root_cause",
                "error": "No dataset provided."
            })

        else:

            metric_column = state.get("metric_column")

            if not metric_column:

                result["root_cause_result"] = {
                    "status": "input_required",
                    "message": (
                        "Please provide a numeric metric column "
                        "for root cause analysis."
                    )
                }
                skipped.append({
                    "agent": "root_cause",
                    "reason": "Numeric metric column not specified."
                })

            else:

                try:

                    print("\nRunning Root Cause Agent...")

                    root_result = run_root_cause_agent(
                        question=question,
                        df=df,
                        metric_column=metric_column,
                        group_columns=state.get(
                            "group_columns"
                        ),
                        date_column=state.get("date_column"),
                        use_llm=enable_llm
                    )

                    result["root_cause_result"] = root_result

                    executed.append("root_cause")

                except Exception as error:

                    errors.append({
                        "agent": "root_cause",
                        "error": str(error)
                    })

    # ------------------------------------------------
    # 6. VISUALIZATION AGENT
    # ------------------------------------------------

    if "visualization" in selected:

        if df is None:

            errors.append({
                "agent": "visualization",
                "error": "No dataset provided."
            })

        else:

            try:

                print("\nRunning Visualization Agent...")

                ds_id = state.get("dataset_id")
                chart_dir = (
                    f"reports/eda/{ds_id}"
                    if ds_id and ds_id != "workflow-dataset"
                    else "outputs/workflow_charts"
                )

                visualization_result = run_visualization_agent(
                    df=df,
                    output_dir=chart_dir,
                    question=question
                )

                result["visualization_result"] = (
                    visualization_result
                )

                executed.append("visualization")

            except Exception as error:

                errors.append({
                    "agent": "visualization",
                    "error": str(error)
                })

    # Remove duplicates.
    executed = list(dict.fromkeys(executed))

    return {
        **result,
        "executed_agents": executed,
        "skipped_agents": skipped,
        "errors": errors
    }
