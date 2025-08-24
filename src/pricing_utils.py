import json
import os
import logging
from typing import Dict, Optional

# ----------------- Setup Logging -----------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("cloud_cost_agent.log"),
        logging.StreamHandler()
    ]
)

HOURS_PER_MONTH = 720


# Load pricing.json safely
def load_pricing_table(filepath: str = "data/pricing.json") -> Dict:
    """
    Loads the pricing JSON file and returns a dict.
    Handles file not found, JSON decode errors, and empty content.
    """
    if not os.path.exists(filepath):
        logging.error("Pricing file not found at: %s", filepath)
        raise FileNotFoundError(f"Pricing file not found at: {filepath}")

    try:
        with open(filepath, "r") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                logging.error("Invalid format: pricing.json root must be a dictionary")
                raise ValueError("Invalid pricing.json format: root must be a dictionary")
            logging.info("Pricing table loaded successfully from %s", filepath)
            return data
    except json.JSONDecodeError as e:
        logging.exception("Error parsing JSON from %s", filepath)
        raise


# Pricing utilities with error handling
def get_ec2_cost(
    instance_type: str,
    hours: int = HOURS_PER_MONTH,
    pricing_table: Optional[Dict] = None,
) -> float:
    if hours <= 0:
        logging.error("Invalid hours: %s. Must be greater than 0.", hours)
        raise ValueError("Hours must be greater than 0")

    pricing_table = pricing_table or load_pricing_table()
    try:
        rate = pricing_table["EC2"][instance_type]
    except KeyError:
        logging.error("EC2 instance type '%s' not found in pricing table", instance_type)
        raise

    cost = round(rate * hours, 4)
    logging.info("EC2 cost calculated for %s (%d hours): %s", instance_type, hours, cost)
    return cost


def get_rds_cost(
    instance_class: str,
    hours: int = HOURS_PER_MONTH,
    pricing_table: Optional[Dict] = None,
) -> float:
    if hours <= 0:
        logging.error("Invalid hours: %s. Must be greater than 0.", hours)
        raise ValueError("Hours must be greater than 0")

    pricing_table = pricing_table or load_pricing_table()
    try:
        rate = pricing_table["RDS"][instance_class]
    except KeyError:
        logging.error("RDS instance class '%s' not found in pricing table", instance_class)
        raise

    cost = round(rate * hours, 4)
    logging.info("RDS cost calculated for %s (%d hours): %s", instance_class, hours, cost)
    return cost


def get_ebs_cost(
    volume_type: str,
    size_gb: int,
    pricing_table: Optional[Dict] = None,
) -> float:
    if size_gb <= 0:
        logging.error("Invalid EBS size: %s GB. Must be greater than 0.", size_gb)
        raise ValueError("EBS size (GB) must be greater than 0")

    pricing_table = pricing_table or load_pricing_table()
    try:
        rate = pricing_table["EBS"][volume_type]
    except KeyError:
        logging.error("EBS volume type '%s' not found in pricing table", volume_type)
        raise

    cost = round(rate * size_gb, 4)
    logging.info("EBS cost calculated for %s (%d GB): %s", volume_type, size_gb, cost)
    return cost


# Example usage with error handling
if __name__ == "__main__":
    try:
        pricing_table = load_pricing_table()

        print("EC2 m5.large monthly:", get_ec2_cost("m5.large", pricing_table=pricing_table))
        print("RDS db.m5.large monthly:", get_rds_cost("db.m5.large", pricing_table=pricing_table))
        print("EBS gp2 500GB monthly:", get_ebs_cost("gp2", size_gb=500, pricing_table=pricing_table))

    except Exception as e:
        logging.exception("An error occurred: %s", e)
