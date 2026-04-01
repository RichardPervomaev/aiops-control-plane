from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

from aiops.contracts.model_contract import LABEL_ORDER, MODEL_INPUT_DIM
from aiops.inference.feature_builder import build_feature_vector
from aiops.utils.paths import project_root

try:
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType
except ImportError as e:
    raise SystemExit(
        "Missing dependency: skl2onnx. Install it inside .venv: pip install skl2onnx"
    ) from e


ROOT_DIR = project_root()
DATA_DIR = ROOT_DIR / "aiops" / "data"
TRAINING_DIR = ROOT_DIR / "aiops" / "training"
REPORTING_DIR = ROOT_DIR / "aiops" / "reporting"
OUTPUT_DIR = TRAINING_DIR / "retrained"

BASE_DATASET_PATH = DATA_DIR / "incident_severity_dataset.csv"
RETRAIN_DATASET_PATH = DATA_DIR / "incident_severity_dataset_retrain.csv"

ACTIVE_JOBLIB_PATH = TRAINING_DIR / "incident_severity_model.joblib"
ACTIVE_ONNX_PATH = TRAINING_DIR / "incident_severity_model.onnx"
ACTIVE_ENCODER_PATH = TRAINING_DIR / "incident_severity_label_encoder.joblib"
BASELINE_METRICS_PATH = TRAINING_DIR / "baseline_metrics.json"

RETRAINED_JOBLIB_PATH = OUTPUT_DIR / "incident_severity_model.joblib"
RETRAINED_ONNX_PATH = OUTPUT_DIR / "incident_severity_model.onnx"
RETRAINED_ENCODER_PATH = OUTPUT_DIR / "incident_severity_label_encoder.joblib"
RETRAINED_METRICS_PATH = OUTPUT_DIR / "metrics.json"
CLASSIFICATION_REPORT_PATH = OUTPUT_DIR / "classification_report.txt"
TRAINING_RUN_SUMMARY_PATH = REPORTING_DIR / "training_run_summary.json"

MLFLOW_EXPERIMENT = "aiops-incident-severity"


def _ensure_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORTING_DIR.mkdir(parents=True, exist_ok=True)


def _detect_label_column(df: pd.DataFrame) -> str:
    candidates = [
        "severity_label",
        "severity",
        "label",
        "target",
        "y",
    ]
    for col in candidates:
        if col in df.columns:
            return col
    raise ValueError(
        f"Could not detect target label column. Available columns: {list(df.columns)}"
    )


def _load_dataset() -> pd.DataFrame:
    source_path = RETRAIN_DATASET_PATH if RETRAIN_DATASET_PATH.exists() else BASE_DATASET_PATH
    if not source_path.exists():
        raise FileNotFoundError(f"Dataset not found: {source_path}")
    df = pd.read_csv(source_path)
    if df.empty:
        raise ValueError(f"Dataset is empty: {source_path}")
    return df


def _build_matrix(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, LabelEncoder, str]:
    label_col = _detect_label_column(df)

    features = [build_feature_vector(row.to_dict()) for _, row in df.iterrows()]
    X = np.asarray(features, dtype=np.float32)

    if X.ndim != 2 or X.shape[1] != MODEL_INPUT_DIM:
        raise ValueError(f"Invalid feature matrix shape: {X.shape}, expected (*, {MODEL_INPUT_DIM})")

    labels_raw = df[label_col].astype(str).str.strip().str.lower().to_numpy()

    label_encoder = LabelEncoder()
    label_encoder.fit(LABEL_ORDER)
    y = label_encoder.transform(labels_raw)

    return X, y, label_encoder, label_col


def _export_onnx(model: RandomForestClassifier) -> None:
    initial_types = [("float_input", FloatTensorType([None, MODEL_INPUT_DIM]))]
    onnx_model = convert_sklearn(
        model,
        initial_types=initial_types,
        target_opset=17,
        options={id(model): {"zipmap": False}},
    )
    with open(RETRAINED_ONNX_PATH, "wb") as f:
        f.write(onnx_model.SerializeToString())


def _copy_active_if_promoted() -> None:
    ACTIVE_JOBLIB_PATH.write_bytes(RETRAINED_JOBLIB_PATH.read_bytes())
    ACTIVE_ONNX_PATH.write_bytes(RETRAINED_ONNX_PATH.read_bytes())
    ACTIVE_ENCODER_PATH.write_bytes(RETRAINED_ENCODER_PATH.read_bytes())


def main() -> None:
    _ensure_dirs()

    tracking_uri = os.getenv(
        "MLFLOW_TRACKING_URI",
        f"file://{ROOT_DIR / 'mlflow_artifacts'}",
    )
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)

    df = _load_dataset()
    X, y, label_encoder, label_col = _build_matrix(df)

    stratify = y if len(np.unique(y)) > 1 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=stratify,
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        class_weight="balanced_subsample",
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    accuracy = float(accuracy_score(y_test, y_pred))
    weighted_f1 = float(f1_score(y_test, y_pred, average="weighted"))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro"))

    label_names = list(label_encoder.classes_)
    recall_values = recall_score(
        y_test,
        y_pred,
        labels=list(range(len(label_names))),
        average=None,
        zero_division=0,
    )
    per_label_recall = {
        label_names[idx]: float(recall_values[idx]) for idx in range(len(label_names))
    }

    report_text = classification_report(
        y_test,
        y_pred,
        target_names=label_names,
        zero_division=0,
    )

    metrics = {
        "accuracy": accuracy,
        "weighted_f1": weighted_f1,
        "macro_f1": macro_f1,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "labels": label_names,
        "per_label_recall": per_label_recall,
        "feature_dim": MODEL_INPUT_DIM,
        "label_column": label_col,
    }

    joblib.dump(model, RETRAINED_JOBLIB_PATH)
    joblib.dump(label_encoder, RETRAINED_ENCODER_PATH)
    _export_onnx(model)

    with open(RETRAINED_METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    with open(CLASSIFICATION_REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report_text)

    with mlflow.start_run():
        mlflow.log_params(
            {
                "model_type": "RandomForestClassifier",
                "n_estimators": 300,
                "max_depth": 12,
                "min_samples_leaf": 2,
                "feature_dim": MODEL_INPUT_DIM,
                "label_column": label_col,
            }
        )
        mlflow.log_metrics(
            {
                "accuracy": accuracy,
                "weighted_f1": weighted_f1,
                "macro_f1": macro_f1,
            }
        )
        mlflow.log_artifact(str(RETRAINED_JOBLIB_PATH))
        mlflow.log_artifact(str(RETRAINED_ONNX_PATH))
        mlflow.log_artifact(str(RETRAINED_ENCODER_PATH))
        mlflow.log_artifact(str(RETRAINED_METRICS_PATH))
        mlflow.log_artifact(str(CLASSIFICATION_REPORT_PATH))

    # если baseline еще нет — инициализируем его
    if not BASELINE_METRICS_PATH.exists():
        with open(BASELINE_METRICS_PATH, "w", encoding="utf-8") as f:
            json.dump(metrics, f, ensure_ascii=False, indent=2)
        _copy_active_if_promoted()

    summary = {
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "model_name": "incident_severity_onnx",
        "artifact_paths": {
            "onnx": str(RETRAINED_ONNX_PATH),
            "joblib": str(RETRAINED_JOBLIB_PATH),
            "label_encoder": str(RETRAINED_ENCODER_PATH),
            "metrics": str(RETRAINED_METRICS_PATH),
        },
        "metrics": metrics,
    }
    with open(TRAINING_RUN_SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("Training completed successfully")
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}")
    print(f"Macro F1: {macro_f1:.4f}")
    print(f"Artifacts saved under: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
