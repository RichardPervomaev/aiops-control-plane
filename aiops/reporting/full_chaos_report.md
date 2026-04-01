# Full Chaos Campaign Report

## Summary

- Total scenarios executed: **7**
- Critical decisions: **2**
- High decisions: **4**
- Medium decisions: **1**
- Low decisions: **0**

## Monitoring Checks

### Prometheus up{}

```json
{
  "status": "success",
  "data": {
    "resultType": "vector",
    "result": [
      {
        "metric": {
          "__name__": "up",
          "instance": "ml-triton:8002",
          "job": "ml-triton"
        },
        "value": [
          1774839178.14,
          "1"
        ]
      },
      {
        "metric": {
          "__name__": "up",
          "instance": "pseudo-prod-service:8010",
          "job": "pseudo-prod-service"
        },
        "value": [
          1774839178.14,
          "1"
        ]
      },
      {
        "metric": {
          "__name__": "up",
          "instance": "localhost:9090",
          "job": "prometheus"
        },
        "value": [
          1774839178.14,
          "1"
        ]
      }
    ]
  }
}
```

### Prometheus ALERTS

```json
{
  "status": "success",
  "data": {
    "resultType": "vector",
    "result": []
  }
}
```

## Scenario Results

### jvm_heap_spike

- timestamp: **2026-03-30T02:51:47.915592+00:00**
- detected fault_type: **memory_pressure**
- target_service: **checkout**
- severity: **high**
- confidence: **0.7055577635765076**
- page_oncall: **True**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: утечка памяти, oversized workload или нехватка memory limits.
- recommended_action: Проверить memory limits, heap usage и динамику роста потребления памяти.
- probabilities:
  - critical: 0.10835898667573929
  - high: 0.7055577635765076
  - low: 0.0
  - medium: 0.1860833466053009

### dependency_timeout

- timestamp: **2026-03-30T02:51:57.939855+00:00**
- detected fault_type: **dependency_timeout**
- target_service: **checkout**
- severity: **critical**
- confidence: **0.8095622062683105**
- page_oncall: **True**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: деградация или таймаут зависимого сервиса / внешнего API.
- recommended_action: Срочно проверить зависимый сервис, включить degraded mode / fallback, ограничить ретраи и уведомить on-call.
- probabilities:
  - critical: 0.8095622062683105
  - high: 0.18595139682292938
  - low: 0.0
  - medium: 0.00448651984333992

### packet_loss

- timestamp: **2026-03-30T02:52:07.963347+00:00**
- detected fault_type: **packet_loss**
- target_service: **checkout**
- severity: **high**
- confidence: **0.4958733916282654**
- page_oncall: **True**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: потеря пакетов, нестабильная сеть или проблемы node/network layer.
- recommended_action: Проверить сеть, packet loss, retries и устойчивость коммуникации между сервисами.
- probabilities:
  - critical: 0.4656207263469696
  - high: 0.4958733916282654
  - low: 0.0
  - medium: 0.038505956530570984

### restart_loop

- timestamp: **2026-03-30T02:52:17.984108+00:00**
- detected fault_type: **restart_loop**
- target_service: **checkout**
- severity: **critical**
- confidence: **0.7238712906837463**
- page_oncall: **True**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: crash loop, ошибка запуска, плохой config/env или failed dependency.
- recommended_action: Срочно проверить последние deployment changes, pod events, env/config, логи контейнера и откатить релиз при необходимости.
- probabilities:
  - critical: 0.7238712906837463
  - high: 0.25441843271255493
  - low: 0.0
  - medium: 0.021710431203246117

### cpu_spike

- timestamp: **2026-03-30T02:52:28.007993+00:00**
- detected fault_type: **cpu_spike**
- target_service: **checkout**
- severity: **medium**
- confidence: **0.8110809326171875**
- page_oncall: **False**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: всплеск CPU, неэффективный код, перегрузка воркеров или резкий рост нагрузки.
- recommended_action: Пока достаточно наблюдения, оптимизации нагрузки и проверки autoscaling.
- probabilities:
  - critical: 0.012000000104308128
  - high: 0.16091904044151306
  - low: 0.01600000075995922
  - medium: 0.8110809326171875

### network_latency

- timestamp: **2026-03-30T02:52:43.035915+00:00**
- detected fault_type: **network_latency**
- target_service: **checkout**
- severity: **high**
- confidence: **0.7628831267356873**
- page_oncall: **True**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: сетевые задержки между сервисами или деградация сети/ingress.
- recommended_action: Проверить latency degradation и зависимые сервисы.
- probabilities:
  - critical: 0.10506302863359451
  - high: 0.7628831267356873
  - low: 0.0
  - medium: 0.1320539116859436

### traffic_surge

- timestamp: **2026-03-30T02:52:53.059641+00:00**
- detected fault_type: **network_latency**
- target_service: **checkout**
- severity: **high**
- confidence: **0.6641413569450378**
- page_oncall: **True**
- feature_vector_size: **26**
- root_cause_hint: Вероятная причина: сетевые задержки между сервисами или деградация сети/ingress.
- recommended_action: Проверить latency degradation и зависимые сервисы.
- probabilities:
  - critical: 0.1902557611465454
  - high: 0.6641413569450378
  - low: 0.0
  - medium: 0.1456029713153839

## Conclusion

Prometheus scraped pseudo-prod and Triton targets, chaos scenarios generated incidents, collector forwarded incidents into aiops-api, and ML returned severity, confidence, root cause hint, and recommended action for each scenario.
