
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime

from backend.agents.state import (
    BusinessState,
    BusinessContext
)

from backend.agents.supervisor import (
    supervisor_node,
    select_agents,
    auto_detect_columns
)

from backend.agents.agent_runner import (
    run_specialist_agents
)

from backend.agents.decision_support_agent import (
    run_decision_support_agent
)

from backend.agents.response_formatter import (
    format_business_response
)


# =====================================================
# NODE 1: SPECIALIST AGENT EXECUTION
# =====================================================

def specialist_node(
    state: BusinessState,
    runtime: Runtime[BusinessContext]
):

    print("\n========== SPECIALIST NODE ==========")

    return run_specialist_agents(
        state,
        runtime
    )


# =====================================================
# NODE 2: DECISION SUPPORT
# =====================================================

def decision_support_node(
    state: BusinessState,
    runtime: Runtime[BusinessContext]
):

    print("\n========== DECISION SUPPORT NODE ==========")

    selected = state.get("selected_agents", [])

    context = runtime.context

    enable_llm = context.get(
        "enable_llm_agents",
        False
    )

    should_run = (
        "decision_support" in selected
        or any(
            state.get(key)
            for key in [
                "root_cause_result",
                "ml_prediction_result"
            ]
        )
    )

    if not should_run:

        return {
            "decision_support_result": None
        }

    try:

        result = run_decision_support_agent(
            question=state["question"],

            analyst_result=state.get(
                "data_analyst_result"
            ),

            root_cause_result=state.get(
                "root_cause_result"
            ),

            prediction_result=state.get(
                "ml_prediction_result"
            ),

            visualization_result=state.get(
                "visualization_result"
            ),

            use_llm=enable_llm
        )

        return {
            "decision_support_result": result
        }

    except Exception as error:

        errors = list(state.get("errors", []))

        errors.append({
            "agent": "decision_support",
            "error": str(error)
        })

        return {
            "errors": errors,
            "decision_support_result": None
        }


# =====================================================
# NODE 3: FINAL RESPONSE FORMATTER
# =====================================================

def response_node(state: BusinessState):

    print("\n========== RESPONSE FORMATTER ==========")

    result = format_business_response(state)

    return {
        "final_answer": result["final_answer"],
        "status": result["status"]
    }


# =====================================================
# BUILD LANGGRAPH
# =====================================================

def build_business_graph():

    builder = StateGraph(
        BusinessState,
        context_schema=BusinessContext
    )

    builder.add_node(
        "supervisor",
        supervisor_node
    )

    builder.add_node(
        "specialists",
        specialist_node
    )

    builder.add_node(
        "decision_support",
        decision_support_node
    )

    builder.add_node(
        "response",
        response_node
    )

    builder.add_edge(
        START,
        "supervisor"
    )

    builder.add_edge(
        "supervisor",
        "specialists"
    )

    builder.add_edge(
        "specialists",
        "decision_support"
    )

    builder.add_edge(
        "decision_support",
        "response"
    )

    builder.add_edge(
        "response",
        END
    )

    memory = InMemorySaver()

    return builder.compile(
        checkpointer=memory
    )


# =====================================================
# CREATE GRAPH
# =====================================================

business_graph = build_business_graph()


# =====================================================
# EXECUTE WORKFLOW
# =====================================================

def run_business_workflow(
    question: str,
    df=None,
    thread_id="business-session-1",
    dataset_id="workflow-dataset",
    target_column=None,
    task_type=None,
    feature_columns=None,
    confirm_task=False,
    metric_column=None,
    group_columns=None,
    date_column=None,
    enable_llm_agents=False,
    semantic_mapping=None,
    database_enabled=False,
    conversation_history=None
):

    if not isinstance(question, str) or not question.strip():

        raise ValueError(
            "Question cannot be empty."
        )

    # Smart column auto-detection when optional column inputs are omitted
    if df is not None:
        predicted_agents = select_agents(question)
        auto_cols = auto_detect_columns(question, df, predicted_agents)
        metric_column = metric_column or auto_cols.get("metric_column")
        group_columns = group_columns or auto_cols.get("group_columns")
        date_column = date_column or auto_cols.get("date_column")
        target_column = target_column or auto_cols.get("target_column")

    initial_state = {

        "question": question,

        "conversation_history": conversation_history or [],

        "dataset_id": dataset_id,

        "target_column": target_column,

        "task_type": task_type,

        "feature_columns": feature_columns,

        "confirm_task": confirm_task,

        "metric_column": metric_column,

        "group_columns": group_columns,

        "date_column": date_column,

        "selected_agents": [],

        "executed_agents": [],

        "skipped_agents": [],

        "errors": [],

        "final_answer": "",

        "status": "running"

    }

    context = {

        "dataset": df,

        "enable_llm_agents": enable_llm_agents,

        "semantic_mapping": semantic_mapping,

        "database_enabled": database_enabled

    }

    config = {

        "configurable": {

            "thread_id": thread_id

        }

    }

    result = business_graph.invoke(

        initial_state,

        config=config,

        context=context

    )

    return result
