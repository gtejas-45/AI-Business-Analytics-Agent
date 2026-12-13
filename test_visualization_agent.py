
import pandas as pd
import numpy as np

from pathlib import Path

from backend.agents.visualization_agent import (
    run_visualization_agent
)


def main():

    print("\n========== VISUALIZATION AGENT TEST ==========")

    np.random.seed(42)

    dates = pd.date_range(
        start="2025-01-01",
        periods=100,
        freq="D"
    )

    df = pd.DataFrame({
        "OrderDate": dates,
        "Region": np.random.choice(
            ["North", "South", "East", "West"],
            100
        ),
        "Category": np.random.choice(
            ["Technology", "Furniture", "Office Supplies"],
            100
        ),
        "Sales": np.random.randint(500, 5000, 100),
        "Profit": np.random.randint(50, 1000, 100),
        "Quantity": np.random.randint(1, 20, 100)
    })

    result = run_visualization_agent(
        df=df,
        output_dir="outputs/test_charts",
        question="Show business sales and profit patterns.",
        max_charts=8
    )

    print("\nSTATUS:")
    print(result["status"])

    print("\nTOTAL CHARTS:")
    print(result["total_charts"])

    print("\nNUMERIC COLUMNS:")
    print(result["numeric_columns"])

    print("\nCATEGORICAL COLUMNS:")
    print(result["categorical_columns"])

    print("\nDATETIME COLUMNS:")
    print(result["datetime_columns"])

    print("\nGENERATED CHARTS:")

    for chart in result["charts"]:

        print("\nChart:", chart["chart_name"])
        print("Description:", chart["description"])
        print("File:", chart["file_path"])

        assert Path(chart["file_path"]).exists()

    assert result["status"] == "success"
    assert result["total_charts"] > 0

    print("\nVISUALIZATION AGENT TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
