import json
import logging
from src import pricing_utils
from .rules import recommend_resize, categorize_resource

# === Logger Setup ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

def analyze_resource(resource):
    recommendations = []

    try:
        service = resource.get("service")
        instance_class = resource.get("instance_class")
        region = resource.get("region", "us-east-1")
        usage_amount = resource.get("usage_amount", 0)
        metrics = resource.get("metrics", {})
        actual_cost = float(resource.get("monthly_cost_usd", 0))

        if not service:
            logging.warning(f"Skipping resource {resource.get('resource_id')} → missing 'service'")
            return []

        # --- EC2 Analysis ---
        if service == "EC2":
            try:
                est_cost = pricing_utils.get_ec2_cost(instance_class, usage_amount)
            except Exception as e:
                logging.error(f"EC2 pricing lookup failed for {instance_class}: {e}")
                est_cost = actual_cost

            cpu = float(metrics.get("cpu_utilization_pct", 0))
            mem = float(metrics.get("memory_utilization_pct", 0))

            if cpu < 10 and mem < 15:
                recommendations.append({
                    "action": "Terminate EC2",
                    "reason": f"Idle instance (CPU {cpu}%, Mem {mem}%)",
                    "current_cost": actual_cost,
                    "potential_savings": actual_cost
                })
            else:
                try:
                    resize_to = recommend_resize(service, instance_class, cpu, mem)
                    if resize_to:
                        target_cost = pricing_utils.get_ec2_cost(resize_to, usage_amount)
                        savings = max(actual_cost - target_cost, 0)
                        if savings > 0:
                            recommendations.append({
                                "action": "Resize EC2",
                                "reason": f"Underutilized (CPU {cpu}%, Mem {mem}%)",
                                "current_class": instance_class,
                                "recommended_class": resize_to,
                                "current_cost": actual_cost,
                                "potential_savings": savings
                            })
                except Exception as e:
                    logging.error(f"EC2 resize failed for {instance_class}: {e}")

        # --- RDS Analysis ---
        elif service == "RDS":
            try:
                est_cost = pricing_utils.get_rds_cost(instance_class, usage_amount)
            except Exception as e:
                logging.error(f"RDS pricing lookup failed for {instance_class}: {e}")
                est_cost = actual_cost

            cpu = float(metrics.get("cpu_utilization_pct", 0))
            mem = float(metrics.get("memory_utilization_pct", 0))
            connections = int(metrics.get("connections", 0))

            if cpu < 10 and mem < 15 and connections < 10:
                recommendations.append({
                    "action": "Terminate RDS",
                    "reason": f"Idle DB (CPU {cpu}%, Mem {mem}%, Conns {connections})",
                    "current_cost": actual_cost,
                    "potential_savings": actual_cost
                })
            else:
                try:
                    resize_to = recommend_resize(service, instance_class, cpu, mem)
                    if resize_to:
                        target_cost = pricing_utils.get_rds_cost(resize_to, usage_amount)
                        savings = max(actual_cost - target_cost, 0)
                        if savings > 0:
                            recommendations.append({
                                "action": "Resize RDS",
                                "reason": f"Underutilized DB (CPU {cpu}%, Mem {mem}%)",
                                "current_class": instance_class,
                                "recommended_class": resize_to,
                                "current_cost": actual_cost,
                                "potential_savings": savings
                            })
                except Exception as e:
                    logging.error(f"RDS resize failed for {instance_class}: {e}")

        # --- EBS Analysis ---
        elif service == "EBS":
            try:
                size_gb = int(resource.get("size_gb", 0))
                volume_type = resource.get("volume_type", "gp2")
                est_cost = pricing_utils.get_ebs_cost(volume_type, size_gb)

                iops = int(metrics.get("iops", 0))
                if iops < 20 and size_gb > 200:
                    recommendations.append({
                        "action": "Delete/Reduce EBS volume",
                        "reason": f"Low IOPS {iops}, oversized {size_gb}GB",
                        "current_cost": actual_cost,
                        "potential_savings": actual_cost
                    })
            except Exception as e:
                logging.error(f"EBS analysis failed for {resource.get('resource_id')}: {e}")

        else:
            logging.warning(f"Unknown service {service} in resource {resource.get('resource_id')}")

    except Exception as e:
        logging.critical(f"Analysis crashed for resource {resource.get('resource_id')}: {e}", exc_info=True)

    return recommendations


# === MAIN PIPELINE ===
def run_analysis():
    try:
        with open("data/mock-data-10.json") as f:
            resources = json.load(f)
    except FileNotFoundError:
        logging.critical("mock-data.json not found in /data directory.")
        return
    except json.JSONDecodeError as e:
        logging.critical(f"Invalid JSON format in mock-data.json: {e}")
        return

    all_recommendations = []
    total_savings = 0.0

    for resource in resources:
        try:
            recs = analyze_resource(resource)
            all_recommendations.extend(recs)
            for r in recs:
                total_savings += float(r.get("potential_savings", 0))
        except Exception as e:
            logging.error(f"Failed to process resource {resource.get('resource_id')}: {e}")

    # === Report ===
    print("\n==== Cloud Cost Slayer Report ====")
    for rec in all_recommendations:
        print(
            f"[{rec['action']}] {rec['reason']} | "
            f"Current Cost: ${rec['current_cost']} → "
            f"Save ${rec['potential_savings']}"
        )
    print(f"\n💰 Total Potential Savings: ${round(total_savings, 2)}")


if __name__ == "__main__":
    run_analysis()
