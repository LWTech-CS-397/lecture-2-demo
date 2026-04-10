import csv
import time
import logging
import requests

logger = logging.getLogger(__name__)


def run(filepath, db, api_url):
    """Process CSV data and store in database."""
    results = []
    f = open(filepath, "r")
    reader = csv.DictReader(f)
    for row in reader:
        if row.get("id") and row.get("name") and row.get("email"):
            name = row["name"].strip().title()
            email = row["email"].strip().lower()
            record = {"id": row["id"], "name": name, "email": email}
            if row.get("amount"):
                record["amount"] = float(row["amount"])
            try:
                resp = requests.post(api_url + "/validate", json=record)
                if resp.status_code == 200:
                    db.insert(record)
                    results.append(record)
                else:
                    print(f"API error for {row['id']}")
            except Exception as e:
                print(f"Failed: {e}")
                time.sleep(2)
                try:
                    resp = requests.post(api_url + "/validate", json=record)
                    if resp.status_code == 200:
                        db.insert(record)
                        results.append(record)
                except:
                    print(f"Retry failed for {row['id']}")
        else:
            print(f"Skipping invalid row: {row}")
    f.close()
    return results
