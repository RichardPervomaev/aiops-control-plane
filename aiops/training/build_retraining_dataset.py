from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from aiops.utils.paths import project_root


ROOT_DIR = project_root()
BASE_DATASET_PATH = ROOT_DIR / "aiops" / "data" / "incident_severity_dataset.csv"
FEEDBACK_PATH = ROOT_DIR / "aiops" / "data" / "incident_feedback.jsonl"
OUTPUT_PATH = ROOT_DIR / "aiops" / "data" / "incident_severity_dataset_retrain.csv"

FEATURE_COLUMNS = [
    "fault_type",
    "target_service",
    "critical_service_flag",
    "affected_services_count",
    "latency_p95_delta",
    "error_rate_delta",
    "restart_count",
    "cpu_usage_delta",
    "memory_usage_delta",
    "alert_count",
    "log_anomaly_score",
    "k8s_event_count",
]

TARGET_COLUMN = "severity_label"


def load_feedback_rows(feedback_path: Path) -> list[dict]:
    if not feedback_path.exists():
        print(f"Feedback file not found: {feedback_path}")
        return []

    rows: list[dict] = []
    with feedback_path.open("r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"Skipping invalid JSON line {line_num}: {e}")
                continue

            actual_label = item.get("actual_severity_label")
            if not actual_label:
                continue

            try:
                row = {
                    "fault_type": str(item["fault_type"]),
                    "target_service": str(item["target_service"]),
                    "critical_service_flag": int(item["critical_service_flag"]),
                    "affected_services_count": int(item["affected_services_count"]),
                    "latency_p95_delta": float(item["latency_p95_delta"]),
                    "error_rate_delta": float(item["error_rate_delta"]),
                    "restart_count": int(item["restart_count"]),
                    "cpu_usage_delta": float(item["cpu_usage_delta"]),
                    "memory_usage_delta": float(item["memory_usage_delta"]),
                    "alert_count": int(item["alert_count"]),
                    "log_anomaly_score": float(item["log_anomaly_score"]),
                    "k8s_event_count": int(item["k8s_event_count"]),
                    "severity_label": str(actual_label),
                }
            except KeyError as e:
                print(f"Skipping feedback row missing field {e}")
                continue
            except (TypeError, ValueError) as e:
                print(f"Skipping feedback row with bad value types: {e}")
                continue

            rows.append(row)

    return rows


def main() -> None:
    if not BASE_DATASET_PATH.exists():
        raise FileNotFoundError(f"Base dataset not found: {BASE_DATASET_PATH}")

    base_df = pd.read_csv(BASE_DATASET_PATH)
    print(f"Loaded base dataset: {BASE_DATASET_PATH}")
    print(f"Base rows: {len(base_df)}")

    required_columns = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing_cols = [c for c in required_columns if c not in base_df.columns]
    if missing_cols:
        raise ValueError(f"Base dataset is missing required columns: {missing_cols}")

    feedback_rows = load_feedback_rows(FEEDBACK_PATH)
    feedback_df = pd.DataFrame(feedback_rows, columns=required_columns)

    print(f"Loaded valid feedback rows: {len(feedback_df)}")

    combined_df = pd.concat(
        [base_df[required_columns], feedback_df[required_columns]],
        ignore_index=True,
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    combined_df.to_csv(OUTPUT_PATH, index=False)

    print(f"Retraining dataset saved to: {OUTPUT_PATH}")
    print(f"Total rows in retraining dataset: {len(combined_df)}")
    print(f"Added feedback rows: {len(feedback_df)}")


if __name__ == "__main__":
    main()
