import json
import logging
from datetime import datetime

# === Logger Setup ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def build_report(findings, summary, format="markdown", approvals_required=False):
    """
    Generate a structured report from findings + summary.
    Highlights AI-generated reasons if available.

    Args:
        findings (list[dict])
        summary (dict)
        format (str): "markdown", "json", or "both"
        approvals_required (bool)

    Returns:
        dict: {
            report_md: str,
            report_json: dict,
            approvals: {required: bool, status: str}
        }
    """
    try:
        if not isinstance(findings, list):
            raise ValueError("findings must be a list")
        if not isinstance(summary, dict):
            raise ValueError("summary must be a dictionary")
        if format not in ["markdown", "json", "both"]:
            logging.warning(f"Invalid format '{format}' provided. Defaulting to 'markdown'.")
            format = "markdown"

        approvals = {
            "required": approvals_required,
            "status": "pending" if approvals_required else "approved"
        }

        # Prepare JSON report
        report_json = {
            "generated_at": datetime.utcnow().isoformat(),
            "findings": findings,
            "summary": summary,
            "approvals": approvals
        }

        # Prepare Markdown report
        report_md = None
        if format in ["markdown", "both"]:
            try:
                report_md = f"# Cloud Cost Slayer Report\n"
                report_md += f"Generated at: {report_json['generated_at']}\n\n"

                # Summary section
                report_md += f"## Summary\n"
                report_md += f"- Total Current Cost: ${summary.get('total_current_cost', 0):.2f}\n"
                report_md += f"- Total Potential Savings: ${summary.get('total_potential_savings', 0):.2f}\n"
                report_md += f"- Savings by Service:\n"
                for svc, amt in summary.get("by_service", {}).items():
                    report_md += f"  - {svc}: ${amt:.2f}\n"

                # Findings section
                report_md += f"\n## Findings\n"
                if findings:
                    for f in findings:
                        reason_text = f.get('reason', '')
                        ai_note = f" *(AI-generated explanation)*" if 'generate_reason' in f else ''
                        report_md += (
                            f"- [{f.get('action', 'unknown')}] {f.get('service', 'unknown')} "
                            f"{f.get('resource_id', 'unknown')} → {reason_text}{ai_note}, "
                            f"Current: ${f.get('current_cost', 0):.2f}, "
                            f"Potential Savings: ${f.get('potential_savings', 0):.2f}\n"
                        )
                else:
                    report_md += "- No actionable findings.\n"

                # Approval status
                report_md += f"\n**Status:** {'Pending Approval' if approvals_required else 'Approved'}\n"
            except Exception as e:
                logging.error(f"Failed to build Markdown report: {e}", exc_info=True)
                report_md = None

        logging.info("Report successfully generated")
        return {
            "report_md": report_md,
            "report_json": report_json if format in ["json", "both"] else None,
            "approvals": approvals
        }

    except Exception as e:
        logging.critical(f"Report generation failed: {e}", exc_info=True)
        return {
            "report_md": None,
            "report_json": None,
            "approvals": {"required": approvals_required, "status": "error"}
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
            "potential_savings": 100,
            "generate_reason": True  # Flag indicating AI-generated reason
        }
    ]

    mock_summary = {
        "total_current_cost": 100,
        "total_potential_savings": 100,
        "by_service": {"EC2": 100}
    }

    report = build_report(mock_findings, mock_summary, format="both", approvals_required=True)
    print(report["report_md"])
