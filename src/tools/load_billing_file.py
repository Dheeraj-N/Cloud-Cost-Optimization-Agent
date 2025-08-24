import json
import os
import logging

# === Logger Setup ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

def load_billing_file(file_path: str):
    """
    Load AWS billing data JSON into memory.

    Args:
        file_path (str): Path to JSON billing file

    Returns:
        dict: {
            "resources": [...],   # list of resource dicts
            "metadata": {
                "source": str,
                "record_count": int
            }
        }

    Logs errors instead of raising in production scenarios.
    """
    if not file_path or not isinstance(file_path, str):
        logging.error("file_path must be a non-empty string")
        return {"resources": [], "metadata": {"source": None, "record_count": 0}}

    if not os.path.exists(file_path):
        logging.critical(f"Billing file not found: {file_path}")
        return {"resources": [], "metadata": {"source": None, "record_count": 0}}

    try:
        with open(file_path, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        logging.critical(f"Invalid JSON in billing file {file_path}: {e}")
        return {"resources": [], "metadata": {"source": os.path.basename(file_path), "record_count": 0}}
    except Exception as e:
        logging.critical(f"Unexpected error reading billing file {file_path}: {e}", exc_info=True)
        return {"resources": [], "metadata": {"source": os.path.basename(file_path), "record_count": 0}}

    if not isinstance(data, list):
        logging.error(f"Billing file {file_path} must contain a list of resources, got {type(data)}")
        return {"resources": [], "metadata": {"source": os.path.basename(file_path), "record_count": 0}}

    logging.info(f"Loaded {len(data)} resources from {file_path}")
    return {
        "resources": data,
        "metadata": {
            "source": os.path.basename(file_path),
            "record_count": len(data)
        }
    }


# === Example Usage ===
if __name__ == "__main__":
    billing_data = load_billing_file("data/mock-data-10.json")
    print(billing_data["metadata"])
