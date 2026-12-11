"""Build Bonds delivery receipts only from Telegram message_id evidence."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

EXPECTED_PHOTOS = (
    "curve_comparison.png",
    "yields.png",
    "spreads.png",
    "volatility.png",
    "zscore.png",
    "butterfly.png",
)
EXPECTED_COMPONENTS = len(EXPECTED_PHOTOS) + 1


def _valid_message_id(value):
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return value > 0
    if isinstance(value, str):
        return value.isdigit() and int(value) > 0
    return False


def build_receipt(records, run_id, repository, date_brt, timestamp_utc=None):
    """Count only unique expected components with a valid Telegram message_id."""
    scoped = [
        item for item in records
        if isinstance(item, dict)
        and str(item.get("run_id") or "") == str(run_id or "")
        and item.get("repository") == repository
        and item.get("date_brt") == date_brt
        and _valid_message_id(item.get("message_id"))
    ]

    photos = {}
    executive = []
    for item in scoped:
        if item.get("method") == "sendPhoto" and item.get("report_key") in EXPECTED_PHOTOS:
            photos.setdefault(item["report_key"], item["message_id"])
        elif item.get("method") == "sendMessage" and item.get("report_key") == "executive":
            executive.append(item["message_id"])

    executive_id = executive[0] if executive else None
    missing = [name for name in EXPECTED_PHOTOS if name not in photos]
    if executive_id is None:
        missing.append("executive")

    delivered = len(photos) + (1 if executive_id is not None else 0)
    status = "DELIVERED" if not missing else ("PARTIAL" if delivered else "FAILED")
    now = datetime.now(timezone.utc)

    return {
        "report": "bonds",
        "status": status,
        "timestamp_utc": timestamp_utc or now.isoformat(),
        "date_brt": date_brt,
        "run_id": str(run_id) if run_id is not None else None,
        "repository": repository,
        "expected_components": EXPECTED_COMPONENTS,
        "delivered_components": delivered,
        "photo_message_ids": [photos[name] for name in EXPECTED_PHOTOS if name in photos],
        "executive_message_ids": [executive_id] if executive_id is not None else [],
        "missing_components": missing,
        "delivery_evidence": scoped,
    }


def main():
    path = Path("delivery/telegram-delivery.jsonl")
    records = []
    if path.exists():
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    receipt = build_receipt(
        records=records,
        run_id=os.getenv("GITHUB_RUN_ID"),
        repository=os.getenv("GITHUB_REPOSITORY"),
        date_brt=datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat(),
    )
    Path("delivery").mkdir(exist_ok=True)
    with Path("delivery/receipt.json").open("w", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(
        "Delivery receipt:", receipt["status"],
        "components", receipt["delivered_components"], "/", EXPECTED_COMPONENTS,
        "missing", receipt["missing_components"],
    )


if __name__ == "__main__":
    main()
