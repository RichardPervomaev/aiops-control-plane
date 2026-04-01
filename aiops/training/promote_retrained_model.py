from __future__ import annotations

import json
import shutil
from pathlib import Path

from aiops.utils.paths import project_root


ROOT_DIR = project_root()
TRAINING_DIR = ROOT_DIR / "aiops" / "training"
OUTPUT_DIR = TRAINING_DIR / "retrained"
REPORTING_DIR = ROOT_DIR / "aiops" / "reporting"

BASELINE_METRICS_PATH = TRAINING_DIR / "baseline_metrics.json"
RETRAINED_METRICS_PATH = OUTPUT_DIR / "metrics.json"

ACTIVE_JOBLIB_PATH = TRAINING_DIR / "incident_severity_model.joblib"
ACTIVE_ONNX_PATH = TRAINING_DIR / "incident_severity_model.onnx"
ACTIVE_ENCODER_PATH = TRAINING_DIR / "incident_severity_label_encoder.joblib"

RETRAINED_JOBLIB_PATH = OUTPUT_DIR / "incident_severity_model.joblib"
RETRAINED_ONNX_PATH = OUTPUT_DIR / "incident_severity_model.onnx"
RETRAINED_ENCODER_PATH = OUTPUT_DIR / "incident_severity_label_encoder.joblib"

PROMOTION_REPORT_PATH = REPORTING_DIR / "promotion_decision.json"


def _load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_promotion_rule(baseline: dict, retrained: dict) -> tuple[bool, list[str]]:
    reasons: list[str] = []

    baseline_accuracy = float(baseline.get("accuracy", 0.0))
    baseline_weighted_f1 = float(baseline.get("weighted_f1", 0.0))
    baseline_macro_f1 = float(baseline.get("macro_f1", 0.0))

    retrained_accuracy = float(retrained.get("accuracy", 0.0))
    retrained_weighted_f1 = float(retrained.get("weighted_f1", 0.0))
    retrained_macro_f1 = float(retrained.get("macro_f1", 0.0))

    if retrained_macro_f1 < baseline_macro_f1:
        reasons.append(
            f"macro_f1 ухудшился: {retrained_macro_f1:.4f} < {baseline_macro_f1:.4f}"
        )
    if retrained_weighted_f1 < baseline_weighted_f1:
        reasons.append(
            f"weighted_f1 ухудшился: {retrained_weighted_f1:.4f} < {baseline_weighted_f1:.4f}"
        )
    if retrained_accuracy < (baseline_accuracy - 0.005):
        reasons.append(
            f"accuracy упал сильнее допустимого порога: {retrained_accuracy:.4f} < {baseline_accuracy:.4f} - 0.005"
        )

    baseline_low_recall = float(baseline.get("per_label_recall", {}).get("low", 0.0))
    retrained_low_recall = float(retrained.get("per_label_recall", {}).get("low", 0.0))
    if baseline_low_recall and retrained_low_recall < baseline_low_recall:
        reasons.append(
            f"recall по классу 'low' ухудшился: {retrained_low_recall:.4f} < {baseline_low_recall:.4f}"
        )

    return len(reasons) == 0, reasons


def _promote() -> None:
    shutil.copy2(RETRAINED_JOBLIB_PATH, ACTIVE_JOBLIB_PATH)
    shutil.copy2(RETRAINED_ONNX_PATH, ACTIVE_ONNX_PATH)
    shutil.copy2(RETRAINED_ENCODER_PATH, ACTIVE_ENCODER_PATH)
    shutil.copy2(RETRAINED_METRICS_PATH, BASELINE_METRICS_PATH)


def main() -> None:
    REPORTING_DIR.mkdir(parents=True, exist_ok=True)

    required_files = [
        BASELINE_METRICS_PATH,
        RETRAINED_METRICS_PATH,
        RETRAINED_JOBLIB_PATH,
        RETRAINED_ONNX_PATH,
        RETRAINED_ENCODER_PATH,
    ]
    missing = [str(p) for p in required_files if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing required files: {missing}")

    baseline = _load_json(BASELINE_METRICS_PATH)
    retrained = _load_json(RETRAINED_METRICS_PATH)

    passed, reasons = check_promotion_rule(baseline, retrained)

    decision = {
        "passed": passed,
        "reasons": reasons,
        "baseline_metrics_path": str(BASELINE_METRICS_PATH),
        "retrained_metrics_path": str(RETRAINED_METRICS_PATH),
    }

    with open(PROMOTION_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(decision, f, ensure_ascii=False, indent=2)

    if passed:
        _promote()
        print("Promotion PASSED")
        print("Retrained artifacts promoted to active model")
    else:
        print("Promotion REJECTED")
        print("Reasons:")
        for reason in reasons:
            print(f" - {reason}")
        # reject = это не crash пайплайна, а нормальное бизнес-решение
        return


if __name__ == "__main__":
    main()
