import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("CloudCostSlayerAgent.ResizeRecommender")

# Mapping of possible downsizing recommendations
DOWNSIZE_MAP = {
    "EC2": {
        "t3.small": "t2.micro",
        "t3.medium": "t3.small",
        "m5.large": "t3.large",
        "c5.2xlarge": "c5.xlarge",
        "t3.large": "t3.medium",
        "t2.micro": "t2.micro",   # already smallest
        "c5.xlarge": "m5.large",
        "m5.xlarge": "m5.large"   # same-level fallback
    },
    "EBS": {
        "gp3": "gp2",
        "gp2": "sc1",
        "io1": "gp3",
        "sc1": "sc1"  # already lowest tier
    },
    "RDS": {
        "db.t3.micro": "db.t4g.micro",
        "db.m5.large": "db.t3.medium",
        "db.r5.2xlarge": "db.m5.large",
        "db.t3.medium": "db.t3.micro",
        "db.t4g.micro": "db.t4g.micro"  # already minimal
    }
}


def recommend_resize(service, instance_class, cpu, mem):
    """
    Recommend a smaller instance/storage class based on utilization.
    Returns downsized instance/storage if possible, else None.

    Parameters:
        service (str): AWS service type (EC2, EBS, RDS).
        instance_class (str): Current instance/volume class.
        cpu (float): Average CPU utilization percentage.
        mem (float): Average Memory utilization percentage.

    Returns:
        str | None: Recommended smaller instance/volume, or None if no change.
    """
    try:
        if not isinstance(service, str) or not isinstance(instance_class, str):
            logger.error("Invalid input types: service=%s, instance_class=%s", service, instance_class)
            return None

        if not isinstance(cpu, (int, float)) or not isinstance(mem, (int, float)):
            logger.error("CPU and Memory utilization must be numbers. Got cpu=%s, mem=%s", cpu, mem)
            return None

        service = service.strip()
        instance_class = instance_class.strip()

        # Apply downsizing logic
        if cpu < 30 and mem < 40:
            downsized = DOWNSIZE_MAP.get(service, {}).get(instance_class)
            if downsized:
                logger.info(
                    "Recommendation: %s %s (CPU=%.2f%%, Mem=%.2f%%) → %s",
                    service, instance_class, cpu, mem, downsized
                )
                return downsized
            else:
                logger.warning(
                    "No downsizing rule found for %s %s (CPU=%.2f%%, Mem=%.2f%%)",
                    service, instance_class, cpu, mem
                )
                return None
        else:
            logger.debug(
                "Utilization within acceptable range for %s %s (CPU=%.2f%%, Mem=%.2f%%)",
                service, instance_class, cpu, mem
            )
            return None

    except Exception as e:
        logger.exception(
            "Unexpected error while processing resize recommendation for %s %s",
            service, instance_class
        )
        return None


# === Example usage ===
if __name__ == "__main__":
    test_cases = [
        ("EC2", "t3.large", 10, 25),  # Low utilization → recommend resize
        ("RDS", "db.r5.2xlarge", 15, 20),  # Low utilization → recommend resize
        ("EBS", "gp3", 0, 0),  # Storage class check
        ("EC2", "t2.micro", 5, 10),  # Already smallest → None
        ("EC2", "unknown.type", 10, 20),  # Invalid type → warning
        (123, "t3.medium", 10, 20),  # Invalid input type → error
    ]

    for svc, inst, cpu, mem in test_cases:
        rec = recommend_resize(svc, inst, cpu, mem)
        logger.info("Final recommendation for %s %s → %s", svc, inst, rec)
