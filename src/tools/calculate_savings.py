import logging
from collections import defaultdict

# === Logger Setup ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def calculate_savings(findings):
    """
    Summarize total potential savings from flagged resources.

    Args:
        findings (list[dict]): output from detect_waste

    Returns:
        dict: summary containing total costs and savings by service
    """
    try:
        if not isinstance(findings, list):
            raise ValueError("findings must be a list of dictionaries")

        total_current_cost = 0.0
        total_potential_savings = 0.0
        by_service = defaultdict(float)

        for f in findings:
            try:
                current_cost = float(f.get("current_cost", 0))
                potential_savings = float(f.get("potential_savings", 0))
                service = f.get("service", "Unknown")

                total_current_cost += current_cost
                total_potential_savings += potential_savings
                by_service[service] += potential_savings
            except Exception as inner_e:
                logging.warning(f"Skipping invalid finding entry {f}: {inner_e}")

        summary = {
            "total_current_cost": total_current_cost,
            "total_potential_savings": total_potential_savings,
            "by_service": dict(by_service)
        }

        logging.info(
            f"Calculated savings: Total Current Cost=${total_current_cost:.2f}, "
            f"Total Potential Savings=${total_potential_savings:.2f}"
        )
        return summary

    except Exception as e:
        logging.critical(f"Failed to calculate savings: {e}", exc_info=True)
        return {
            "total_current_cost": 0.0,
            "total_potential_savings": 0.0,
            "by_service": {}
        }


# === Example Usage ===
if __name__ == "__main__":
    mock_findings = [
        {
            "resource_id": "i-123abc",
            "service": "EC2",
            "action": "Terminate EC2",
            "reason": "Idle instance (CPU 5%, Mem 10%)",
            "current_cost": 100,
            "potential_savings": 100
        },
        {
            "resource_id": "db-456def",
            "service": "RDS",
            "action": "Resize RDS",
            "reason": "Underutilized DB",
            "current_cost": 200,
            "potential_savings": 80
        }
    ]

    summary = calculate_savings(mock_findings)
    print(summary)
