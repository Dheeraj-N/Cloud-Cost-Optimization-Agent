import logging

# === Logging Configuration ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("CloudCostSlayerAgent.ResourceAnalyzer")

# === Downsizing Rules ===
DOWNSIZE_MAP = {
    "EC2": {
        "t3.small": "t2.micro",
        "t3.medium": "t3.small",
        "m5.large": "t3.large",
        "c5.2xlarge": "c5.xlarge",
        "t3.large": "t3.medium",
        "t2.micro": "t2.micro",   # already smallest
        "c5.xlarge": "m5.large",
        "m5.xlarge": "m5.large"   # fallback same-level
    },
    "EBS": {
        "gp3": "gp2",
        "gp2": "sc1",
        "io1": "gp3",
        "sc1": "sc1"
    },
    "RDS": {
        "db.t3.micro": "db.t4g.micro",
        "db.m5.large": "db.t3.medium",
        "db.r5.2xlarge": "db.m5.large",
        "db.t3.medium": "db.t3.micro",
        "db.t4g.micro": "db.t4g.micro"
    }
}


# === Recommender ===
def recommend_resize(service, instance_class, cpu, mem):
    """
    Recommend a smaller instance/storage class based on utilization.
    Returns downsized instance/storage if possible, else None.
    """
    try:
        if not isinstance(service, str) or not isinstance(instance_class, str):
            logger.error("Invalid input types: service=%s, instance_class=%s", service, instance_class)
            return None

        if not isinstance(cpu, (int, float)) or not isinstance(mem, (int, float)):
            logger.error("CPU and Memory utilization must be numeric. Got cpu=%s, mem=%s", cpu, mem)
            return None

        service = service.strip()
        instance_class = instance_class.strip()

        if cpu < 30 and mem < 40:
            downsized = DOWNSIZE_MAP.get(service, {}).get(instance_class)
            if downsized:
                logger.info(
                    "Recommendation: %s %s (CPU=%.2f%%, Mem=%.2f%%) → %s",
                    service, instance_class, cpu, mem, downsized
                )
                return downsized
            else:
                logger.warning("No downsizing rule found for %s %s", service, instance_class)
                return None
        else:
            logger.debug("Utilization OK for %s %s (CPU=%.2f%%, Mem=%.2f%%)", service, instance_class, cpu, mem)
            return None

    except Exception:
        logger.exception("Error during resize recommendation for %s %s", service, instance_class)
        return None


# === Categorizer ===
def categorize_resource(service, instance_class, cpu, mem):
    """
    Categorize resource usage into underutilized, overutilized, or optimal.
    Uses recommend_resize for downsizing suggestions.
    """
    try:
        if not all(isinstance(v, (int, float)) for v in [cpu, mem]):
            logger.error("CPU and Memory values must be numeric. Got cpu=%s, mem=%s", cpu, mem)
            return {"category": "invalid", "recommendation": None}

        # Underutilized
        if cpu < 30 and mem < 40:
            recommendation = recommend_resize(service, instance_class, cpu, mem)
            return {
                "category": "underutilized",
                "recommendation": recommendation or "Consider stopping if unused"
            }

        # Overutilized
        elif cpu > 80 or mem > 80:
            return {
                "category": "overutilized",
                "recommendation": "Upsize instance/storage class"
            }

        # Optimal
        else:
            return {"category": "optimal", "recommendation": None}

    except Exception:
        logger.exception("Error categorizing resource %s %s", service, instance_class)
        return {"category": "error", "recommendation": None}


# === Example Usage ===
if __name__ == "__main__":
    test_cases = [
        ("EC2", "t3.large", 15, 25),      # underutilized → recommend resize
        ("EC2", "t2.micro", 10, 20),      # underutilized but already smallest
        ("RDS", "db.r5.2xlarge", 20, 25), # underutilized → resize
        ("EBS", "gp3", 0, 0),             # underutilized → resize
        ("EC2", "m5.large", 85, 70),      # overutilized
        ("RDS", "db.t3.medium", 50, 45),  # optimal
    ]

    for svc, inst, cpu, mem in test_cases:
        result = categorize_resource(svc, inst, cpu, mem)
        logger.info("Result for %s %s → %s", svc, inst, result)
