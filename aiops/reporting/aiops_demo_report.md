# AIOps Demo Report

Generated at: **2026-03-27T05:32:46.378494 UTC**

## Executive Summary

- Total scored incidents: **24**
- Total feedback records: **1**
- Average model confidence: **0.7445**
- Feedback label changes: **0**
- Feedback correction rate: **0.0%**

## Predicted Severity Distribution

- **critical**: 11
- **high**: 5
- **medium**: 5
- **low**: 3

## Incidents by Target Service

- **payment**: 8
- **checkout**: 5
- **inventory**: 4
- **cart**: 3
- **recommendation**: 3
- **auth**: 1

## Incidents by Fault Type

- **dependency_timeout**: 6
- **network_latency**: 4
- **packet_loss**: 3
- **cpu_spike**: 3
- **memory_pressure**: 3
- **restart_loop**: 3
- **pod_kill**: 1
- **traffic_surge**: 1

## On-call Decision Summary

- **page_oncall=true**: 16
- **page_oncall=false**: 8

## Feedback Usefulness

- **useful=true**: 1

## Predicted vs Actual Labels

- **critical -> critical**: 1

## Recent Scored Incidents

### Incident #1

- timestamp: **2026-03-27T05:32:39.971567**
- fault_type: **dependency_timeout**
- target_service: **payment**
- predicted severity: **critical**
- confidence: **0.8104057312011719**
- page_oncall: **True**
- root_cause_hint: Вероятная причина: деградация или таймаут зависимого сервиса / внешнего API.
- recommended_action: Срочно проверить зависимый сервис, включить degraded mode / fallback, ограничить ретраи и уведомить on-call.

### Incident #2

- timestamp: **2026-03-27T05:32:39.983436**
- fault_type: **network_latency**
- target_service: **checkout**
- predicted severity: **high**
- confidence: **0.7986583709716797**
- page_oncall: **True**
- root_cause_hint: Вероятная причина: сетевые задержки между сервисами или деградация сети/ingress.
- recommended_action: Проверить последние изменения, метрики и логи сервиса; подготовить mitigation до перехода в critical.

### Incident #3

- timestamp: **2026-03-27T05:32:39.995763**
- fault_type: **packet_loss**
- target_service: **payment**
- predicted severity: **critical**
- confidence: **0.8116275072097778**
- page_oncall: **True**
- root_cause_hint: Вероятная причина: потеря пакетов, нестабильная сеть или проблемы node/network layer.
- recommended_action: Проверить network path, ingress, service-to-service connectivity, ошибки на node и срочно эскалировать on-call.

### Incident #4

- timestamp: **2026-03-27T05:32:40.001812**
- fault_type: **cpu_spike**
- target_service: **cart**
- predicted severity: **low**
- confidence: **0.8243717551231384**
- page_oncall: **False**
- root_cause_hint: Вероятная причина: всплеск CPU, неэффективный код, перегрузка воркеров или резкий рост нагрузки.
- recommended_action: Пока достаточно наблюдения, но инцидент стоит записать в историю для последующего анализа.

### Incident #5

- timestamp: **2026-03-27T05:32:40.015889**
- fault_type: **memory_pressure**
- target_service: **inventory**
- predicted severity: **medium**
- confidence: **0.7359936833381653**
- page_oncall: **False**
- root_cause_hint: Вероятная причина: утечка памяти, oversized workload или нехватка memory limits.
- recommended_action: Провести диагностику, наблюдать за динамикой метрик и подготовить corrective action.

### Incident #6

- timestamp: **2026-03-27T05:32:40.024079**
- fault_type: **restart_loop**
- target_service: **recommendation**
- predicted severity: **critical**
- confidence: **0.5021411180496216**
- page_oncall: **True**
- root_cause_hint: Вероятная причина: crash loop, ошибка запуска, плохой config/env или failed dependency.
- recommended_action: Срочно проверить последние deployment changes, pod events, env/config, логи контейнера и откатить релиз при необходимости.

### Incident #7

- timestamp: **2026-03-27T05:32:40.030401**
- fault_type: **pod_kill**
- target_service: **checkout**
- predicted severity: **medium**
- confidence: **0.7872310876846313**
- page_oncall: **False**
- root_cause_hint: Вероятная причина: аварийное завершение pod, eviction, kill signal или node pressure.
- recommended_action: Провести диагностику, наблюдать за динамикой метрик и подготовить corrective action.

### Incident #8

- timestamp: **2026-03-27T05:32:40.039935**
- fault_type: **traffic_surge**
- target_service: **checkout**
- predicted severity: **high**
- confidence: **0.7800816893577576**
- page_oncall: **True**
- root_cause_hint: Вероятная причина: всплеск пользовательского трафика или неуспевающий autoscaling.
- recommended_action: Проверить последние изменения, метрики и логи сервиса; подготовить mitigation до перехода в critical.

### Incident #9

- timestamp: **2026-03-27T05:32:40.051222**
- fault_type: **network_latency**
- target_service: **inventory**
- predicted severity: **medium**
- confidence: **0.5374341011047363**
- page_oncall: **False**
- root_cause_hint: Вероятная причина: сетевые задержки между сервисами или деградация сети/ingress.
- recommended_action: Провести диагностику, наблюдать за динамикой метрик и подготовить corrective action.

### Incident #10

- timestamp: **2026-03-27T05:32:40.059933**
- fault_type: **dependency_timeout**
- target_service: **auth**
- predicted severity: **high**
- confidence: **0.6935306787490845**
- page_oncall: **True**
- root_cause_hint: Вероятная причина: деградация или таймаут зависимого сервиса / внешнего API.
- recommended_action: Проверить последние изменения, метрики и логи сервиса; подготовить mitigation до перехода в critical.

## Recent Feedback Records

### Feedback #1

- timestamp: **2026-03-27T05:23:40.818672**
- fault_type: **dependency_timeout**
- target_service: **payment**
- predicted: **critical**
- actual: **critical**
- was_useful: **True**
- operator_note: manual validation

## Conclusion

Демо подтверждает end-to-end сценарий AIOps severity scoring: incident features -> Triton inference -> API enrichment -> live event logging -> human feedback -> последующий retraining.
