import os
import mlflow

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
mlflow.set_experiment("aiops-local-demo")

with mlflow.start_run(run_name="smoke-test"):
    mlflow.log_param("model_type", "baseline")
    mlflow.log_param("environment", "local")
    mlflow.log_metric("accuracy", 0.91)
    mlflow.log_metric("f1_score", 0.88)

    with open("/tmp/mlflow-note.txt", "w", encoding="utf-8") as f:
        f.write("AIOps MLflow smoke test artifact\n")

    mlflow.log_artifact("/tmp/mlflow-note.txt")

print("MLflow smoke test completed")
