
from backend.agents.business_analyst import (
    ask_business_question
)


# ==========================================
# 1. SAMPLE ANALYTICS CONTEXT
# ==========================================

analytics_context = {

    "dataset": {

        "name": "retail_dataset",

        "total_records": 5000

    },

    "kpis": {

        "total_sales": 250000,

        "total_profit": 45000,

        "profit_margin_percentage": 18

    },

    "category_analysis": {

        "Technology": {

            "sales": 120000,

            "profit": 30000

        },

        "Furniture": {

            "sales": 80000,

            "profit": 5000

        },

        "Office Supplies": {

            "sales": 50000,

            "profit": 10000

        }

    },

    "anomalies": {

        "total_anomalies": 12

    }

}


# ==========================================
# 2. FIRST QUESTION
# ==========================================

print("\n========== BUSINESS ANALYST TEST ==========")

question = (

    "Which category is performing best "
    "and which category needs improvement?"

)


result = ask_business_question(

    question=question,

    analytics_context=analytics_context

)


print("\nQuestion:")

print(result["question"])


print("\nAI Business Analyst Answer:")

print(result["answer"])


# ==========================================
# 3. CONVERSATION HISTORY
# ==========================================

chat_history = [

    {

        "role": "user",

        "content": result["question"]

    },

    {

        "role": "assistant",

        "content": result["answer"]

    }

]


# ==========================================
# 4. FOLLOW-UP QUESTION
# ==========================================

print("\n========== FOLLOW-UP TEST ==========")

follow_up_question = (

    "What actions should the business take "
    "to improve Furniture profitability?"

)


follow_up_result = ask_business_question(

    question=follow_up_question,

    analytics_context=analytics_context,

    chat_history=chat_history

)


print("\nFollow-up question:")

print(follow_up_question)


print("\nFollow-up answer:")

print(follow_up_result["answer"])


# ==========================================
# 5. FINAL RESULT
# ==========================================

print("\n========== MODULE 10 COMPLETED ==========")

print("Model:", result["model"])

print("Chatbot testing completed.")
