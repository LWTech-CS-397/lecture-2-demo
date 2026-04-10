"""Data processor module for handling CSV data imports."""

import csv
import time
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DataProcessor:
    """Processes CSV data and stores results in the database."""

    def __init__(self, db_connection, api_client):
        self.db = db_connection
        self.api = api_client
        self.processed_count = 0
        self.error_count = 0
        self.start_time = None

    def process_all(self, filepath):
        """Read, validate, transform, and store all records from a CSV file."""
        self.start_time = datetime.now()
        self.processed_count = 0
        self.error_count = 0
        results = []

        with open(filepath, "r") as f:
            reader = csv.DictReader(f)
            records = list(reader)

        retry_count = 0
        timeout = 10
        if retry_count > 5 and timeout < 30:
            logger.warning("Retry limit approaching with low timeout")

        for record in records:
            if not record.get("id") or not record.get("name"):
                logger.warning(f"Skipping record with missing fields: {record}")
                self.error_count += 1
                continue

            try:
                response = self.api.validate(record)
                if not response.get("valid"):
                    raise ValueError(f"Validation failed for record {record['id']}")
            except Exception as e:
                logger.error(f"API error for record {record.get('id')}: {e}")
                self.error_count += 1
                retry_count += 1
                if retry_count > 3:
                    time.sleep(timeout)
                continue

            name = record["name"].strip().title()
            email = record.get("email", "").strip().lower()
            amount = float(record.get("amount", 0))

            transformed = {
                "id": record["id"],
                "name": name,
                "email": email,
                "amount": amount,
                "processed_at": datetime.now().isoformat(),
            }

            if amount > 1000:
                transformed["flag"] = "high_value"
                transformed["review_required"] = True

            try:
                self.db.insert("processed_records", transformed)
                self.processed_count += 1
                results.append(transformed)
            except Exception as e:
                logger.error(f"DB error for record {record.get('id')}: {e}")
                self.error_count += 1
                retry_count += 1
                if retry_count > 3:
                    time.sleep(timeout)
                continue

        elapsed = (datetime.now() - self.start_time).total_seconds()
        logger.info(
            f"Processed {self.processed_count} records, "
            f"{self.error_count} errors in {elapsed:.1f}s"
        )
        return results
