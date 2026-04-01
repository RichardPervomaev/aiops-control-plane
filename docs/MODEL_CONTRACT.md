# Model Contract

## Active model
incident_severity_onnx

## Input tensor
- name: float_input
- dtype: FP32
- shape: [1, 26]

## Label order
1. critical
2. high
3. low
4. medium

## Feature order

### Fault type one-hot (8)
1. fault_type__cpu_spike
2. fault_type__dependency_timeout
3. fault_type__jvm_heap_spike
4. fault_type__memory_pressure
5. fault_type__network_latency
6. fault_type__packet_loss
7. fault_type__restart_loop
8. fault_type__traffic_surge

### Target service one-hot (8)
9. target_service__checkout
10. target_service__payment
11. target_service__catalog
12. target_service__search
13. target_service__auth
14. target_service__gateway
15. target_service__inventory
16. target_service__unknown

### Numeric features (10)
17. critical_service_flag
18. affected_services_count
19. latency_p95_delta
20. error_rate_delta
21. restart_count
22. cpu_usage_delta
23. memory_usage_delta
24. alert_count
25. log_anomaly_score
26. k8s_event_count
