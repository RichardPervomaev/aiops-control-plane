# Demo сценарий

## Что показать
1. Portal с состоянием платформы
2. Метрики и Grafana
3. Генерация инцидента
4. Scoring через API
5. Автодействие и audit trail
6. Retraining pipeline
7. Promotion новой модели
8. Triton-backed online inference

## Быстрый demo flow
### 1. Проверка API
`curl http://localhost:8004/health`

### 2. Score incident
POST `/aiops/incidents/score`

### 3. Посмотреть portal state
GET `/aiops/portal/state`

### 4. Запустить retraining pipeline
`scripts/run_retraining_pipeline.sh`

### 5. Проверить Triton model
GET `/v2/models/incident_severity_onnx`
