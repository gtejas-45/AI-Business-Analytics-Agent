
import json


def run_decision_support_agent(
    question,
    analyst_result=None,
    root_cause_result=None,
    prediction_result=None,
    visualization_result=None,
    use_llm=False
):
    """
    Combine specialist agent outputs into business decisions.
    """

    analyst_result = analyst_result or {}
    root_cause_result = root_cause_result or {}
    prediction_result = prediction_result or {}
    visualization_result = visualization_result or {}

    evidence = []
    recommendations = []
    risks = []

    # -------------------------------------------------
    # 1. Collect Data Analyst evidence
    # -------------------------------------------------

    if analyst_result.get("status") == "success":

        evidence.append({
            "source": "Data Analyst Agent",
            "finding": "Data analysis completed successfully."
        })

    # -------------------------------------------------
    # 2. Collect Root Cause evidence
    # -------------------------------------------------

    if root_cause_result.get("status") == "success":

        observations = root_cause_result.get(
            "observations",
            []
        )

        for observation in observations:

            evidence.append({
                "source": "Root Cause Agent",
                "finding": observation
            })

        anomalies = root_cause_result.get(
            "anomalies",
            {}
        )

        anomaly_count = anomalies.get("count", 0)

        if anomaly_count > 0:

            risks.append({
                "risk": (
                    f"{anomaly_count} unusual values were "
                    "detected in the selected metric."
                ),
                "priority": "Medium",
                "reason": (
                    "These values may influence business "
                    "analysis and should be investigated."
                )
            })

            recommendations.append({
                "action": (
                    "Investigate unusual metric values "
                    "before making major business decisions."
                ),
                "priority": "High",
                "basis": "IQR anomaly detection"
            })

        group_comparisons = root_cause_result.get(
            "group_comparisons",
            []
        )

        if group_comparisons:

            recommendations.append({
                "action": (
                    "Investigate the reasons behind "
                    "differences in group-level performance."
                ),
                "priority": "Medium",
                "basis": "Group-level metric comparison"
            })

        time_trend = root_cause_result.get(
            "time_trend",
            []
        )

        if len(time_trend) >= 2:

            first_value = time_trend[0]["total"]
            last_value = time_trend[-1]["total"]

            if last_value < first_value:

                recommendations.append({
                    "action": (
                        "Review the periods with declining "
                        "metric values and investigate "
                        "operational or market changes."
                    ),
                    "priority": "High",
                    "basis": "Observed downward period trend"
                })

            elif last_value > first_value:

                recommendations.append({
                    "action": (
                        "Identify which factors coincide "
                        "with the observed metric growth."
                    ),
                    "priority": "Medium",
                    "basis": "Observed upward period trend"
                })

    # -------------------------------------------------
    # 3. Collect ML Prediction evidence
    # -------------------------------------------------

    if prediction_result.get("status") == "success":

        metrics = prediction_result.get(
            "metrics",
            {}
        )

        evidence.append({
            "source": "ML Prediction Agent",
            "finding": "Prediction model training completed.",
            "metrics": metrics
        })

        recommendations.append({
            "action": (
                "Validate model predictions against new "
                "unseen business data before using them "
                "for operational decisions."
            ),
            "priority": "Medium",
            "basis": "ML prediction results"
        })

        risks.append({
            "risk": (
                "Model performance may change when new "
                "business data becomes available."
            ),
            "priority": "Medium",
            "reason": (
                "Model quality should be monitored "
                "after deployment."
            )
        })

    elif prediction_result.get("status") == "confirmation_required":

        evidence.append({
            "source": "ML Prediction Agent",
            "finding": (
                "Prediction task requires user confirmation."
            )
        })

    # -------------------------------------------------
    # 4. Collect visualization evidence
    # -------------------------------------------------

    if visualization_result.get("status") == "success":

        evidence.append({
            "source": "Visualization Agent",
            "finding": (
                f"{visualization_result.get('total_charts', 0)} "
                "charts generated."
            )
        })

    # -------------------------------------------------
    # 5. Default recommendation when evidence is limited
    # -------------------------------------------------

    if not recommendations:

        recommendations.append({
            "action": (
                "Collect more relevant business data and "
                "complete the required analysis before "
                "making strategic decisions."
            ),
            "priority": "High",
            "basis": "Insufficient analysis evidence"
        })

    # -------------------------------------------------
    # 6. Optional Groq explanation
    # -------------------------------------------------

    llm_explanation = None

    if use_llm:

        prompt = f"""
You are a senior business decision support analyst.

User question:
{question}

Available evidence:
{json.dumps(evidence, indent=2)}

Existing recommendations:
{json.dumps(recommendations, indent=2)}

Risks:
{json.dumps(risks, indent=2)}

Instructions:
1. Use only the supplied evidence.
2. Never invent numbers, findings, or business facts.
3. Clearly separate facts from assumptions.
4. Do not claim correlation proves causation.
5. Give practical, measurable recommendations.
6. Mention when evidence is insufficient.
7. Prioritize recommendations by business importance.

Prepare:
- Executive summary
- Key findings
- Recommended actions
- Business risks
- Further investigation required
"""

        from backend.agents.llm_client import invoke_llm_safe

        ok, content, meta = invoke_llm_safe(prompt, expect_json=False)
        if ok and content:
            llm_explanation = content
        else:
            llm_explanation = meta.get(
                "reason",
                "LLM decision explanation unavailable — showing structured rule-based recommendations.",
            )

    # -------------------------------------------------
    # 7. Final decision support result
    # -------------------------------------------------

    return {
        "status": "success",
        "question": question,
        "evidence": evidence,
        "recommendations": recommendations,
        "risks": risks,
        "llm_explanation": llm_explanation,
        "limitations": [
            "Recommendations depend on the supplied agent outputs.",
            "Predictions are not guaranteed future outcomes.",
            "Business actions should be validated using domain knowledge."
        ]
    }
