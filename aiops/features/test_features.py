import unittest

from aiops.contracts.model_contract import MODEL_INPUT_DIM, feature_name_to_index
from aiops.features.incident_severity_features import build_feature_vector


class TestIncidentSeverityFeatures(unittest.TestCase):
    def test_basic_cpu_spike(self):
        incident = {
            "fault_type": "cpu_spike",
            "target_service": "checkout",
            "critical_service_flag": 0,
            "affected_services_count": 1,
            "latency_p95_delta": 72,
            "error_rate_delta": 1,
            "restart_count": 0,
            "cpu_usage_delta": 96,
            "memory_usage_delta": 58,
            "alert_count": 1,
            "log_anomaly_score": 0.24,
            "k8s_event_count": 0,
        }
        features = build_feature_vector(incident)
        idx = feature_name_to_index()
        self.assertEqual(len(features), MODEL_INPUT_DIM)
        self.assertEqual(features[idx["fault_type__cpu_spike"]], 1.0)
        self.assertEqual(features[idx["target_service__checkout"]], 1.0)
        self.assertTrue(all(isinstance(x, (int, float)) for x in features))

    def test_unknown_service_goes_to_unknown_bucket(self):
        incident = {
            "fault_type": "dependency_timeout",
            "target_service": "billing",
        }
        features = build_feature_vector(incident)
        idx = feature_name_to_index()
        self.assertEqual(len(features), MODEL_INPUT_DIM)
        self.assertEqual(features[idx["fault_type__dependency_timeout"]], 1.0)
        self.assertEqual(features[idx["target_service__unknown"]], 1.0)

    def test_unknown_fault_type_falls_back_to_contract_bucket(self):
        incident = {
            "fault_type": "pod_kill",
            "target_service": "checkout",
        }
        features = build_feature_vector(incident)
        idx = feature_name_to_index()
        self.assertEqual(features[idx["fault_type__traffic_surge"]], 1.0)


if __name__ == "__main__":
    unittest.main()
