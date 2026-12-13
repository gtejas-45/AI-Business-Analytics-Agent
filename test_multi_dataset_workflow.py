
import numpy as np
import pandas as pd

from backend.agents.workflow import run_business_workflow


def create_sales_dataset():

    np.random.seed(10)

    return pd.DataFrame({

        "TransactionDate": pd.date_range(
            "2025-01-01",
            periods=40,
            freq="D"
        ),

        "Product": np.random.choice(
            ["Laptop", "Phone", "Tablet"],
            40
        ),

        "Revenue": np.random.randint(
            1000, 10000, 40
        ),

        "Units": np.random.randint(
            1, 30, 40
        )

    })


def create_employee_dataset():

    np.random.seed(20)

    return pd.DataFrame({

        "JoiningDate": pd.date_range(
            "2024-01-01",
            periods=40,
            freq="D"
        ),

        "Department": np.random.choice(
            ["HR", "IT", "Finance", "Sales"],
            40
        ),

        "Salary": np.random.randint(
            20000, 100000, 40
        ),

        "Experience": np.random.randint(
            1, 15, 40
        )

    })


def run_dataset_test(df, question, dataset_id):

    print("\nTesting dataset:", dataset_id)

    result = run_business_workflow(

        question=question,

        df=df,

        dataset_id=dataset_id,

        enable_llm_agents=False,

        thread_id=dataset_id

    )

    print("Status:", result.get("status"))

    print(
        "Executed agents:",
        result.get("executed_agents")
    )

    print("Errors:", result.get("errors"))

    assert result.get("status") == "success"

    assert "visualization" in result.get(
        "executed_agents", []
    )

    visualization = result.get(
        "visualization_result"
    )

    assert visualization is not None

    assert visualization["total_charts"] > 0

    return result


def main():

    print("\n========== MULTI-DATASET WORKFLOW TEST ==========")

    sales_df = create_sales_dataset()

    employee_df = create_employee_dataset()

    sales_result = run_dataset_test(

        sales_df,

        "Generate charts for this sales dataset.",

        "sales-dataset-test"

    )

    employee_result = run_dataset_test(

        employee_df,

        "Generate charts for this employee dataset.",

        "employee-dataset-test"

    )

    assert sales_result["status"] == "success"

    assert employee_result["status"] == "success"

    print("\nMULTI-DATASET WORKFLOW TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
