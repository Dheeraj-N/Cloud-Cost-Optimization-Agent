import logging
from src.analyzer import analyze_resource
#from src.portia_pipeline import agent  # Import Portia agent for AI reasoning

# === Logger Setup ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def detect_waste(resources, portia_agent=None):
    """
    Analyze a list of resources and return flagged underutilized or unnecessary services.
    Optionally uses Portia agent to generate explanations.
    """
    findings = []
    count_analyzed = 0
    count_flagged = 0

    for res in resources:
        count_analyzed += 1
        try:
            recs = analyze_resource(res)
        except Exception as e:
            logging.error(f"Failed to analyze resource {res.get('resource_id', 'unknown')}: {e}", exc_info=True)
            continue

        if not recs:
            logging.info(f"No findings for resource {res.get('resource_id', 'unknown')}")
            continue

        count_flagged += len(recs)
        for r in recs:
            finding = {
                "resource_id": res.get("resource_id", "unknown"),
                "service": res.get("service", "unknown"),
                "action": r.get("action", "unknown"),
                "reason": r.get("reason", ""),
                "current_cost": float(r.get("current_cost", 0)),
                "potential_savings": float(r.get("potential_savings", 0))
            }

            # ✅ Use Portia agent only if passed
            if portia_agent is not None:
                try:
                    result = portia_agent.execute_tool("generate_reason", {"resource": finding})
                    finding['reason'] = result.get('reason', finding['reason'])
                except Exception as e:
                    logging.warning(f"Failed to generate OpenAI reason for {finding.get('resource_id')}: {e}")

            findings.append(finding)

    logging.info(f"Analyzed {count_analyzed} resources, flagged {count_flagged} findings")
    return {
        "findings": findings,
        "stats": {"count_analyzed": count_analyzed, "count_flagged": count_flagged}
    }



# === Example Usage ===
if __name__ == "__main__":
    # Sample usage with mock data
    mock_resources = [
        {
            "resource_id": "i-123abc",
            "service": "EC2",
            "monthly_cost_usd": 100,
            "metrics": {"cpu_utilization_pct": 5, "memory_utilization_pct": 10},
        }
    ]

    report = detect_waste(mock_resources)
    print(report)
