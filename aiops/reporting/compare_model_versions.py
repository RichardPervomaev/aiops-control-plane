import json
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from aiops.utils.paths import project_root


BASE_DIR = project_root()
AIOPS_DIR = BASE_DIR / "aiops"
TRAINING_DIR = AIOPS_DIR / "training"
RETRAINED_DIR = TRAINING_DIR / "retrained"
REPORTING_DIR = AIOPS_DIR / "reporting"

BASELINE_METRICS_PATH = TRAINING_DIR / "baseline_metrics.json"
BASELINE_REPORT_PATH = TRAINING_DIR / "classification_report.txt"
BASELINE_MODEL_JOBLIB = TRAINING_DIR / "incident_severity_model.joblib"
BASELINE_MODEL_ONNX = TRAINING_DIR / "incident_severity_model.onnx"

RETRAINED_METRICS_PATH = RETRAINED_DIR / "metrics.json"
RETRAINED_REPORT_PATH = RETRAINED_DIR / "classification_report.txt"
RETRAINED_MODEL_JOBLIB = RETRAINED_DIR / "incident_severity_model.joblib"
RETRAINED_MODEL_ONNX = RETRAINED_DIR / "incident_severity_model.onnx"

COMPARISON_JSON_PATH = REPORTING_DIR / "model_comparison.json"
COMPARISON_MD_PATH = REPORTING_DIR / "model_comparison.md"
REGISTRY_HISTORY_PATH = REPORTING_DIR / "model_registry_history.jsonl"

REPORTING_DIR.mkdir(parents=True, exist_ok=True)


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json_if_exists(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def parse_classification_report(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Classification report not found: {path}")

    text = path.read_text(encoding="utf-8")
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]

    per_class = {}
    accuracy = None
    macro_avg = {}
    weighted_avg = {}

    class_line_pattern = re.compile(
        r"^\s*([A-Za-z0-9_\-]+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9]+)\s*$"
    )

    avg_line_pattern = re.compile(
        r"^\s*(macro avg|weighted avg)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9]+)\s*$"
    )

    accuracy_pattern = re.compile(
        r"^\s*accuracy\s+([0-9.]+)\s+([0-9]+)\s*$"
    )

    for line in lines:
        class_match = class_line_pattern.match(line)
        if class_match:
            label, precision, recall, f1, support = class_match.groups()
            per_class[label] = {
                "precision": float(precision),
                "recall": float(recall),
                "f1_score": float(f1),
                "support": int(support),
            }
            continue

        avg_match = avg_line_pattern.match(line)
        if avg_match:
            label, precision, recall, f1, support = avg_match.groups()
            target = macro_avg if label == "macro avg" else weighted_avg
            target.update(
                {
                    "precision": float(precision),
                    "recall": float(recall),
                    "f1_score": float(f1),
                    "support": int(support),
                }
            )
            continue

        acc_match = accuracy_pattern.match(line)
        if acc_match:
            acc, support = acc_match.groups()
            accuracy = {
                "score": float(acc),
                "support": int(support),
            }

    return {
        "per_class": per_class,
        "accuracy": accuracy or {},
        "macro_avg": macro_avg,
        "weighted_avg": weighted_avg,
        "raw_text": text,
    }


def build_metrics_snapshot(metrics_json: dict, parsed_report: dict) -> dict:
    accuracy_score = None
    macro_f1 = None
    weighted_f1 = None

    if metrics_json:
        accuracy_score = metrics_json.get("accuracy")
        macro_f1 = metrics_json.get("macro_f1")
        weighted_f1 = metrics_json.get("weighted_f1")

    if accuracy_score is None:
        accuracy_score = parsed_report.get("accuracy", {}).get("score")

    if macro_f1 is None:
        macro_f1 = parsed_report.get("macro_avg", {}).get("f1_score")

    if weighted_f1 is None:
        weighted_f1 = parsed_report.get("weighted_avg", {}).get("f1_score")

    per_class = parsed_report.get("per_class", {})
    low_metrics = per_class.get("low", {})
    critical_metrics = per_class.get("critical", {})
    high_metrics = per_class.get("high", {})
    medium_metrics = per_class.get("medium", {})

    return {
        "accuracy": accuracy_score,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "recall_low": low_metrics.get("recall"),
        "f1_low": low_metrics.get("f1_score"),
        "recall_critical": critical_metrics.get("recall"),
        "recall_high": high_metrics.get("recall"),
        "recall_medium": medium_metrics.get("recall"),
        "per_class": per_class,
    }


def safe_delta(new_val, old_val):
    if new_val is None or old_val is None:
        return None
    return round(new_val - old_val, 6)


def evaluate_promotion(baseline: dict, candidate: dict) -> dict:
    reasons = []
    decision = "PROMOTE"

    baseline_accuracy = baseline.get("accuracy")
    baseline_macro_f1 = baseline.get("macro_f1")
    baseline_weighted_f1 = baseline.get("weighted_f1")
    baseline_recall_low = baseline.get("recall_low")

    candidate_accuracy = candidate.get("accuracy")
    candidate_macro_f1 = candidate.get("macro_f1")
    candidate_weighted_f1 = candidate.get("weighted_f1")
    candidate_recall_low = candidate.get("recall_low")

    if candidate_macro_f1 is None or baseline_macro_f1 is None:
        decision = "REJECT"
        reasons.append("Не удалось корректно вычислить macro_f1.")
    elif candidate_macro_f1 < baseline_macro_f1:
        decision = "REJECT"
        reasons.append(
            f"macro_f1 ухудшился: {candidate_macro_f1:.4f} < {baseline_macro_f1:.4f}"
        )

    if (
        candidate_weighted_f1 is not None
        and baseline_weighted_f1 is not None
        and candidate_weighted_f1 < baseline_weighted_f1
    ):
        decision = "REJECT"
        reasons.append(
            f"weighted_f1 ухудшился: {candidate_weighted_f1:.4f} < {baseline_weighted_f1:.4f}"
        )

    if (
        candidate_accuracy is not None
        and baseline_accuracy is not None
        and candidate_accuracy < (baseline_accuracy - 0.005)
    ):
        decision = "REJECT"
        reasons.append(
            f"accuracy упал сильнее допустимого порога: {candidate_accuracy:.4f} < {baseline_accuracy:.4f} - 0.005"
        )

    if (
        candidate_recall_low is not None
        and baseline_recall_low is not None
        and candidate_recall_low < baseline_recall_low
    ):
        decision = "REJECT"
        reasons.append(
            f"recall по классу 'low' ухудшился: {candidate_recall_low:.4f} < {baseline_recall_low:.4f}"
        )

    if not reasons and decision == "PROMOTE":
        reasons.append("Кандидат проходит quality gates и может быть повышен.")

    return {
        "decision": decision,
        "reasons": reasons,
        "gates": {
            "macro_f1_must_not_decrease": True,
            "weighted_f1_must_not_decrease": True,
            "accuracy_drop_tolerance": 0.005,
            "low_recall_must_not_decrease": True,
        },
    }


def write_json(path: Path, data: dict) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def render_markdown(comparison: dict) -> str:
    baseline = comparison["baseline"]
    candidate = comparison["candidate"]
    delta = comparison["delta"]
    decision = comparison["promotion_decision"]["decision"]
    reasons = comparison["promotion_decision"]["reasons"]

    lines = []
    lines.append("# Model Comparison Report")
    lines.append("")
    lines.append(f"Generated at: **{comparison['generated_at']}**")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Decision: **{decision}**")
    lines.append(f"- Baseline tag: **{comparison['baseline']['tag']}**")
    lines.append(f"- Candidate tag: **{comparison['candidate']['tag']}**")
    lines.append("")

    lines.append("## Key Metrics")
    lines.append("")
    lines.append("| Metric | Baseline | Candidate | Delta |")
    lines.append("|---|---:|---:|---:|")
    for key in ["accuracy", "macro_f1", "weighted_f1", "recall_low", "f1_low"]:
        b = baseline["metrics"].get(key)
        c = candidate["metrics"].get(key)
        d = delta.get(key)
        b_str = "n/a" if b is None else f"{b:.4f}"
        c_str = "n/a" if c is None else f"{c:.4f}"
        d_str = "n/a" if d is None else f"{d:+.4f}"
        lines.append(f"| {key} | {b_str} | {c_str} | {d_str} |")
    lines.append("")

    lines.append("## Decision Reasons")
    lines.append("")
    for reason in reasons:
        lines.append(f"- {reason}")
    lines.append("")

    lines.append("## Artifact Paths")
    lines.append("")
    lines.append(f"- Baseline joblib: `{comparison['baseline']['artifacts']['joblib_path']}`")
    lines.append(f"- Baseline onnx: `{comparison['baseline']['artifacts']['onnx_path']}`")
    lines.append(f"- Candidate joblib: `{comparison['candidate']['artifacts']['joblib_path']}`")
    lines.append(f"- Candidate onnx: `{comparison['candidate']['artifacts']['onnx_path']}`")
    lines.append("")

    lines.append("## Artifact Hashes")
    lines.append("")
    lines.append(f"- Baseline joblib sha256: `{comparison['baseline']['artifacts']['joblib_sha256']}`")
    lines.append(f"- Baseline onnx sha256: `{comparison['baseline']['artifacts']['onnx_sha256']}`")
    lines.append(f"- Candidate joblib sha256: `{comparison['candidate']['artifacts']['joblib_sha256']}`")
    lines.append(f"- Candidate onnx sha256: `{comparison['candidate']['artifacts']['onnx_sha256']}`")
    lines.append("")

    lines.append("## Interpretation")
    lines.append("")
    lines.append("Этот отчёт фиксирует, почему candidate-модель была допущена или не допущена к повышению.")
    lines.append("Это и есть audit trail ML-процесса: решение принимается не вручную «на глаз», а по правилам.")
    lines.append("")

    return "\n".join(lines)


def main():
    baseline_metrics_json = load_json_if_exists(BASELINE_METRICS_PATH)
    retrained_metrics_json = load_json_if_exists(RETRAINED_METRICS_PATH)

    baseline_report = parse_classification_report(BASELINE_REPORT_PATH)
    retrained_report = parse_classification_report(RETRAINED_REPORT_PATH)

    baseline_metrics = build_metrics_snapshot(baseline_metrics_json, baseline_report)
    candidate_metrics = build_metrics_snapshot(retrained_metrics_json, retrained_report)

    delta = {
        "accuracy": safe_delta(candidate_metrics.get("accuracy"), baseline_metrics.get("accuracy")),
        "macro_f1": safe_delta(candidate_metrics.get("macro_f1"), baseline_metrics.get("macro_f1")),
        "weighted_f1": safe_delta(candidate_metrics.get("weighted_f1"), baseline_metrics.get("weighted_f1")),
        "recall_low": safe_delta(candidate_metrics.get("recall_low"), baseline_metrics.get("recall_low")),
        "f1_low": safe_delta(candidate_metrics.get("f1_low"), baseline_metrics.get("f1_low")),
    }

    promotion_decision = evaluate_promotion(baseline_metrics, candidate_metrics)

    comparison = {
        "generated_at": now_utc_iso(),
        "baseline": {
            "tag": "incident_severity_baseline",
            "metrics": baseline_metrics,
            "artifacts": {
                "joblib_path": str(BASELINE_MODEL_JOBLIB),
                "onnx_path": str(BASELINE_MODEL_ONNX),
                "joblib_sha256": sha256_file(BASELINE_MODEL_JOBLIB),
                "onnx_sha256": sha256_file(BASELINE_MODEL_ONNX),
            },
        },
        "candidate": {
            "tag": "incident_severity_retrained_candidate",
            "metrics": candidate_metrics,
            "artifacts": {
                "joblib_path": str(RETRAINED_MODEL_JOBLIB),
                "onnx_path": str(RETRAINED_MODEL_ONNX),
                "joblib_sha256": sha256_file(RETRAINED_MODEL_JOBLIB),
                "onnx_sha256": sha256_file(RETRAINED_MODEL_ONNX),
            },
        },
        "delta": delta,
        "promotion_decision": promotion_decision,
    }

    write_json(COMPARISON_JSON_PATH, comparison)
    COMPARISON_MD_PATH.write_text(render_markdown(comparison), encoding="utf-8")

    history_record = {
        "generated_at": comparison["generated_at"],
        "baseline_tag": comparison["baseline"]["tag"],
        "candidate_tag": comparison["candidate"]["tag"],
        "decision": promotion_decision["decision"],
        "reasons": promotion_decision["reasons"],
        "delta": delta,
        "baseline_onnx_sha256": comparison["baseline"]["artifacts"]["onnx_sha256"],
        "candidate_onnx_sha256": comparison["candidate"]["artifacts"]["onnx_sha256"],
        "comparison_json_path": str(COMPARISON_JSON_PATH),
        "comparison_md_path": str(COMPARISON_MD_PATH),
    }
    append_jsonl(REGISTRY_HISTORY_PATH, history_record)

    print("Comparison completed successfully.")
    print(f"Comparison JSON: {COMPARISON_JSON_PATH}")
    print(f"Comparison MD:   {COMPARISON_MD_PATH}")
    print(f"History JSONL:   {REGISTRY_HISTORY_PATH}")
    print(f"Decision:        {promotion_decision['decision']}")
    print("Reasons:")
    for reason in promotion_decision["reasons"]:
        print(f" - {reason}")


if __name__ == "__main__":
    main()
