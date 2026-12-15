
from typing import TypedDict, Any


class BusinessState(TypedDict, total=False):

    # User input
    question: str
    conversation_history: list

    # Dataset identification
    dataset_id: str

    # Supervisor routing
    selected_agents: list
    route: str

    # Specialist agent results
    data_analyst_result: Any
    tool_calling_result: Any
    sql_result: Any
    ml_prediction_result: Any
    root_cause_result: Any
    visualization_result: Any
    decision_support_result: Any

    # ML settings
    target_column: str
    task_type: str
    feature_columns: list
    confirm_task: bool

    # Root cause settings
    metric_column: str
    group_columns: list
    date_column: str

    # Execution tracking
    executed_agents: list
    skipped_agents: list
    errors: list

    # Final output
    final_answer: str
    status: str


class BusinessContext(TypedDict, total=False):

    # DataFrame remains outside checkpointed state.
    dataset: Any

    # Optional database query configuration.
    database_enabled: bool

    # LLM quota control.
    enable_llm_agents: bool

    # Optional semantic column mapping.
    semantic_mapping: dict
