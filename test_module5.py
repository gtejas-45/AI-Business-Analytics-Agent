
import pandas as pd

from backend.data_engine.kpi_engine import run_kpi_engine


# ==========================================
# TEST 1: HR DATASET
# ==========================================

hr_data = {

    "Employee_ID": [101, 102, 103, 104, 105],

    "Department": [
        "IT", "HR", "IT", "Finance", "HR"
    ],

    "Salary": [
        50000, 40000, 60000, 55000, 45000
    ],

    "Experience": [
        2, 3, 5, 4, 2
    ]

}

hr_df = pd.DataFrame(hr_data)

hr_report = run_kpi_engine(
    hr_df,
    semantic_mapping={
        "salary": "Salary",
        "employee_id": "Employee_ID"
    },
    group_columns=["Department"],
    metric_columns=["Salary"],
    aggregation="mean"
)

print("\n========== HR KPI REPORT ==========")

print("Average Salary:")
print(hr_report["business_kpis"]["average_salary"])

print("\nDepartment-wise Average Salary:")
print(hr_report["grouped_metrics"])


# ==========================================
# TEST 2: BANKING DATASET
# ==========================================

banking_data = {

    "Account_ID": [201, 202, 203, 204, 205],

    "Account_Type": [
        "Savings", "Current", "Savings",
        "Current", "Savings"
    ],

    "Balance": [
        25000, 50000, 35000, 70000, 40000
    ],

    "Transaction_Amount": [
        2000, 5000, 3000, 7000, 4000
    ],

    "Transaction_Date": [
        "2026-01-10",
        "2026-01-15",
        "2026-02-10",
        "2026-02-20",
        "2026-03-05"
    ]

}

bank_df = pd.DataFrame(banking_data)

bank_report = run_kpi_engine(
    bank_df,
    semantic_mapping={
        "balance": "Balance",
        "transaction_amount": "Transaction_Amount"
    },
    group_columns=["Account_Type"],
    metric_columns=["Balance"],
    aggregation="mean",
    date_column="Transaction_Date",
    period_metric="Transaction_Amount",
    period_frequency="MS"
)

print("\n========== BANKING KPI REPORT ==========")

print("Average Account Balance:")
print(bank_report["business_kpis"]["average_balance"])

print("\nTotal Transaction Value:")
print(
    bank_report["business_kpis"]["total_transaction_value"]
)

print("\nAccount Type-wise Average Balance:")
print(bank_report["grouped_metrics"])

print("\nMonthly Transaction Comparison:")
print(bank_report["period_comparison"])


print("\nALL MODULE 5 TESTS COMPLETED.")
