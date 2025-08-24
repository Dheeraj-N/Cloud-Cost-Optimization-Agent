from tools.load_billing_file import load_billing_file
from tools.detect_waste import detect_waste
from tools.calculate_savings import calculate_savings
from tools.build_report import build_report
from src.portia_pipeline import agent  # Import Portia agent for AI reasoning
import logging

# === Logger Setup ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def run_pipeline(file_path="data/mock-data-10.json"):
    # Step 1: Load data
    billing_data = load_billing_file(file_path)
    resources = billing_data["resources"]
    print(f"📂 Loaded {len(resources)} resources from {billing_data['metadata']['source']}")

    # Step 2: Detect waste
    analysis = detect_waste(resources, portia_agent=agent)
    findings = analysis["findings"]
    stats = analysis["stats"]
    print(f"Resources analyzed: {stats['count_analyzed']}, Flagged: {stats['count_flagged']}")

    # Step 2b: Generate AI reasons for each finding
    for f in findings:
        try:
            result = agent.execute_tool("generate_reason", {"resource": f})
            f['reason'] = result.get('reason', f.get('reason'))
        except Exception as e:
            logging.warning(f"Failed to generate OpenAI reason for {f.get('resource_id')}: {e}")

    # Step 3: Calculate savings summary
    summary = calculate_savings(findings)
    print(f"\n💰 Total Potential Savings: ${summary.get('total_potential_savings', 0):.2f}")

    # Step 4: Build report
    report = build_report(findings, summary)
    print("\n==== Detailed Report ====")
    print(report.get('report_md', report))

if __name__ == "__main__":
    run_pipeline()
