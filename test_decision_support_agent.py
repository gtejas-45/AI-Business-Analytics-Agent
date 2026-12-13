
from backend.agents.decision_support_agent import (
    run_decision_support_agent
)


def main():

    print("\n========== DECISION SUPPORT AGENT TEST ==========")

    # Sample Root Cause Agent output.
    root_cause_result = {
        "status": "success",

        "observations": [
            "Total Profit: 250000.00",
            "Average Profit: 2500.00",
            "North region has the highest profit.",
            "South region has the lowest profit.",
            "Profit declined between the first and last period."
        ],

        "group_comparisons": [
            {
                "group_column": "Region",
                "group_value": "North",
                "total": 150000
            },
            {
                "group_column": "Region",
                "group_value": "South",
                "total": 100000
            }
        ],

        "time_trend": [
            {
                "period": "2025-01-01",
                "total": 150000
            },
            {
                "period": "2025-02-01",
                "total": 100000
            }
        ],

        "anomalies": {
            "count": 5,
            "percentage": 5.0
        }
    }

    # Sample ML Prediction Agent output.
    prediction_result = {
        "status": "success",
        "metrics": {
            "mae": 120.5,
            "rmse": 180.2,
            "r2": 0.91
        }
    }

    # Sample Visualization Agent output.
    visualization_result = {
        "status": "success",
        "total_charts": 6
    }

    # Sample Data Analyst Agent output.
    analyst_result = {
        "status": "success"
    }

    result = run_decision_support_agent(
        question="How can we improve business profitability?",
        analyst_result=analyst_result,
        root_cause_result=root_cause_result,
        prediction_result=prediction_result,
        visualization_result=visualization_result,
        use_llm=False
    )

    print("\nSTATUS:")
    print(result["status"])

    print("\nEVIDENCE:")

    for item in result["evidence"]:
        print(item)

    print("\nRECOMMENDATIONS:")

    for recommendation in result["recommendations"]:
        print(recommendation)

    print("\nRISKS:")

    for risk in result["risks"]:
        print(risk)

    print("\nLIMITATIONS:")

    for limitation in result["limitations"]:
        print("-", limitation)

    assert result["status"] == "success"
    assert len(result["evidence"]) > 0
    assert len(result["recommendations"]) > 0
    assert len(result["risks"]) > 0

    print("\nDECISION SUPPORT AGENT TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
