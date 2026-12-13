
from backend.agents.supervisor import select_agents


def main():

    print("\n========== AGENT ROUTING TEST ==========")

    test_questions = [

        (
            "Analyze total sales and profit",
            ["data_analyst"]
        ),

        (
            "Find the root cause of declining profit",
            ["data_analyst", "root_cause"]
        ),

        (
            "Generate charts and visualize sales",
            ["data_analyst", "visualization"]
        ),

        (
            "Predict future sales",
            ["data_analyst", "ml_prediction"]
        ),

        (
            "Show database analysis history",
            ["data_analyst", "sql"]
        ),

        (
            "Recommend a strategy to improve sales",
            ["data_analyst", "decision_support"]
        )

    ]

    for question, expected in test_questions:

        actual = select_agents(question)

        print("\nQuestion:", question)
        print("Expected:", expected)
        print("Actual:", actual)

        assert actual == expected, (
            f"Routing failed for: {question}"
        )

    print("\nAGENT ROUTING TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
