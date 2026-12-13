
import pandas as pd
import numpy as np

from backend.agents.root_cause_agent import (
    run_root_cause_agent
)


def main():

    print("\n========== ROOT CAUSE AGENT TEST ==========")

    np.random.seed(42)

    dates = pd.date_range(
        start="2025-01-01",
        periods=120,
        freq="D"
    )

    df = pd.DataFrame({
        "OrderDate": dates,
        "Region": np.random.choice(
            ["North", "South", "East", "West"],
            120
        ),
        "Category": np.random.choice(
            ["Technology", "Furniture", "Office Supplies"],
            120
        ),
        "Sales": np.random.randint(500, 5000, 120),
        "Profit": np.random.randint(50, 1000, 120)
    })

    # Add unusual values for testing.
    df.loc[115, "Profit"] = 15000
    df.loc[116, "Profit"] = -10000

    result = run_root_cause_agent(
        question="Analyze unusual profit patterns.",
        df=df,
        metric_column="Profit",
        group_columns=["Region", "Category"],
        date_column="OrderDate",
        frequency="MS",
        use_llm=False
    )

    print("\nSTATUS:")
    print(result["status"])

    print("\nOVERALL SUMMARY:")
    print(result["summary"])

    print("\nGROUP COMPARISONS:")
    for item in result["group_comparisons"][:10]:
        print(item)

    print("\nTIME TREND:")
    for item in result["time_trend"][:5]:
        print(item)

    print("\nCORRELATIONS:")
    print(result["correlations"])

    print("\nANOMALIES:")
    print(result["anomalies"])

    print("\nOBSERVATIONS:")
    for observation in result["observations"]:
        print("-", observation)

    assert result["status"] == "success"
    assert result["summary"]["count"] == 120
    assert len(result["group_comparisons"]) > 0
    assert len(result["time_trend"]) > 0
    assert result["anomalies"]["count"] >= 2

    print("\nROOT CAUSE AGENT TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
