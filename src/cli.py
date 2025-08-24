import argparse
import json
import os
import logging
from src.portia_pipeline import agent, planner_prompt

# ---------------------------
# Logger Setup
# ---------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def main():
    parser = argparse.ArgumentParser(
        description="Cloud Cost Slayer Agent CLI - Analyze AWS cloud spend & detect waste"
    )
    parser.add_argument(
        "--input", "-i", type=str, default="data/mock-data-10.json",
        choices=[
            "data/mock-data-10.json",
            "data/mock-data-20.json",
            "data/mock-data-40.json"
        ],
        help="Path to billing JSON file "
    )
    parser.add_argument(
        "--output", "-o", type=str, default="data/",
        help="Folder to save JSON report"
    )
    parser.add_argument(
        "--approvals", "-a", action="store_true",
        help="Require approvals for terminate/resize actions"
    )

    args = parser.parse_args()

    logging.info(f"🚀 Starting Cloud Cost Slayer Agent on {args.input}")

    # ---------------------------
    # Input Validation
    # ---------------------------
    if not os.path.exists(args.input):
        logging.critical(f"Billing file not found: {args.input}")
        return

    if not os.path.isdir(args.output):
        try:
            os.makedirs(args.output, exist_ok=True)
            logging.info(f"Created output directory: {args.output}")
        except Exception as e:
            logging.critical(f"Failed to create output directory {args.output}: {e}", exc_info=True)
            return

    # ---------------------------
    # Execute Portia Pipeline
    # ---------------------------
    try:
        result = agent.plan_and_execute(
            prompt=planner_prompt,
            input_data={
                "load_billing_file": {"file_path": args.input},
                "build_report": {"format": "markdown", "approvals_required": args.approvals}
            },
            execution_hooks={
                "on_step_start": lambda step_name: logging.info(f"[STEP] Starting {step_name}"),
                "on_step_end": lambda step_name: logging.info(f"[DONE] Finished {step_name}")
            }
        )
    except Exception as e:
        logging.critical(f"Portia pipeline execution failed: {e}", exc_info=True)
        return

    # ---------------------------
    # Display Markdown Report
    # ---------------------------
    md_report = result.get("build_report", {}).get("report_md")
    if md_report:
        print("\n==== Markdown Report ====\n")
        print(md_report)
    else:
        logging.warning("Markdown report is empty")

    # ---------------------------
    # Save JSON Report
    # ---------------------------
    json_report = result.get("build_report", {}).get("report_json")
    if json_report:
        output_path = os.path.join(args.output, "portia_report.json")
        try:
            with open(output_path, "w") as f:
                json.dump(json_report, f, indent=2)
            logging.info(f"✅ JSON report saved to {output_path}")
        except Exception as e:
            logging.error(f"Failed to save JSON report to {output_path}: {e}", exc_info=True)
    else:
        logging.warning("JSON report is empty")

    logging.info("🎯 Cloud Cost Slayer Agent execution completed")

if __name__ == "__main__":
    try:
        print("Cloud Cost Agent")
        main()
    except Exception as e:
        logging.critical(f"Unexpected error in Cloud Cost Slayer Agent CLI: {e}", exc_info=True)
