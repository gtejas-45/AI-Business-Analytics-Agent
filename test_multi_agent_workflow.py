
import numpy as np
import pandas as pd

from backend.agents.workflow import run_business_workflow


def main():

    print("\n========== MULTI-AGENT WORKFLOW TEST ==========")

    np.random.seed(42)

    row_count = 100

    df = pd.DataFrame({

        "OrderDate": pd.date_range(
            start="2025-01-01",
            periods=row_count,
            freq="D"
        ),

        "Region": np.random.choice(
            ["North", "South", "East", "West"],
            row_count
        ),

        "Category": np.random.choice(
            ["Technology", "Furniture", "Office Supplies"],
            row_count
        ),

        "Sales": np.random.randint(
            500, 5000, row_count
        ),

        "Profit": np.random.randint(
            50, 1000, row_count
        ),

        "Quantity": np.random.randint(
            1, 20, row_count
        )

    })

    question = (
        "Analyze profit by region, investigate the root cause, "
        "generate charts, and recommend business actions."
    )

    result = run_business_workflow(

        question=question,

        df=df,

        dataset_id="integration-test-001",

        metric_column="Profit",

        group_columns=["Region", "Category"],

        date_column="OrderDate",

        enable_llm_agents=False,

        thread_id="integration-test-session"

    )

    print("\nWORKFLOW STATUS:")
    print(result.get("status"))

    print("\nSELECTED AGENTS:")
    print(result.get("selected_agents"))

    print("\nEXECUTED AGENTS:")
    print(result.get("executed_agents"))

    print("\nERRORS:")
    print(result.get("errors"))

    print("\nFINAL ANSWER:")
    print(result.get("final_answer"))

    assert result.get("status") == "success"

    assert "data_analyst" in result.get(
        "executed_agents", []
    )

    assert "root_cause" in result.get(
        "executed_agents", []
    )

    assert "visualization" in result.get(
        "executed_agents", []
    )

    assert result.get("decision_support_result") is not None

    print("\nMULTI-AGENT WORKFLOW TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
