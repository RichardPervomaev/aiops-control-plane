# PROJECT MAP — ml-platform

## 1. Главная мысль

Этот проект сейчас крутится вокруг **AIOps severity scoring pipeline**:

1. генерируем / собираем инциденты
2. строим признаки
3. модель предсказывает severity
4. Triton отдаёт inference
5. API обогащает ответ
6. события пишутся в live log
7. оператор может отправить feedback
8. из feedback строим retrain dataset
9. модель переобучается
10. новая модель может быть promoted в active

---

## 2. Что сейчас реально активное

### Активное ML-ядро
- `aiops/data/`
- `aiops/inference/`
- `aiops/training/`
- `aiops/reporting/`
- `api/`
- `triton/models/incident_severity_onnx/`
- `scripts/reload_incident_severity_model.sh`
- `scripts/rollback_incident_severity_model.sh`

### Архив / старое / не текущее ядро
- `archive/`
- root-level старые train/main
- старые triton-модели `linear_model_*`

---

## 3. Папки и их смысл

## `/home/mluser/ml-platform/aiops/data`

Это **данные и генераторы данных**.

### Файлы:
- `generate_incident_dataset.py`  
  Генерирует основной synthetic dataset для обучения severity-модели.

- `generate_feedback_examples.py`  
  Генерирует примеры feedback, если нужен быстрый demo-наполнитель.

- `generate_live_incident_traffic.py`  
  Генерирует поток событий для live/demo сценариев.

- `incident_severity_dataset.csv`  
  Базовый датасет обучения.

- `incident_feedback.jsonl`  
  Лог human feedback от оператора.

- `live_incident_events.jsonl`  
  Лог реальных scored incidents, которые прошли через API.

- `incident_severity_dataset_retrain.csv`  
  Смешанный retrain dataset: baseline data + verified feedback rows.

---

## `/home/mluser/ml-platform/aiops/inference`

Это **логика подготовки признаков и похода в Triton**.

### Файлы:
- `feature_builder.py`  
  Превращает входной incident JSON в числовой вектор длины 26.

- `triton_severity_client.py`  
  Отправляет prepared feature vector в Triton model endpoint и возвращает prediction.

---

## `/home/mluser/ml-platform/aiops/training`

Это **центр ML lifecycle**.

### Основные файлы:
- `train_incident_severity.py`  
  Первая рабочая версия обучения severity-модели.

- `train_incident_severity_v2.py`  
  Следующая итерация обучения.

- `train_incident_severity_v3.py`  
  Текущая/более поздняя версия обучения.

- `build_retraining_dataset.py`  
  Собирает retraining dataset из baseline dataset + feedback.

- `retrain_incident_severity.py`  
  Переобучает модель на retraining dataset и пишет артефакты в `retrained/`.

- `promote_retrained_model.py`  
  Сравнивает retrained metrics с baseline и, если ок, делает promote в active.

### Active artifacts:
- `incident_severity_model.joblib`
- `incident_severity_model.onnx`
- `incident_severity_label_encoder.joblib`

Это **текущая активная модель**, с которой работает serving.

### Метрики:
- `baseline_metrics.json`  
  Метрики baseline-модели, от которых сравниваем retrained.

- `classification_report.txt`  
  Отчёт по текущей active training-версии.

### Папка `retrained/`
Тут лежат артефакты **новой retrained candidate model**:
- `incident_severity_model.joblib`
- `incident_severity_model.onnx`
- `incident_severity_label_encoder.joblib`
- `classification_report.txt`
- `metrics.json`

### Папка `backup/`
Тут хранится backup active-модели перед promote.

---

## `/home/mluser/ml-platform/aiops/reporting`

Это **отчёты и demo replay**.

### Файлы:
- `replay_demo_incidents.py`  
  Отправляет пачку demo incidents в API scoring endpoint.

- `replay_summary.json`  
  Сводка replay.

- `aiops_demo_report.py`  
  Строит markdown-отчёт по live events и feedback.

- `aiops_demo_report.md`  
  Готовый отчёт.

- `compare_model_versions.py`  
  Сравнивает baseline и retrained metrics.

---

## `/home/mluser/ml-platform/api`

Это **внешний HTTP-вход** в систему.

### Файлы:
- `main.py`  
  Основной FastAPI API:
  - health endpoint
  - scoring endpoint
  - feedback endpoint

- `triton_client.py`  
  Клиент для обращения из API в Triton.

- `requirements.txt`  
  Python-зависимости API.

---

## `/home/mluser/ml-platform/triton/models/incident_severity_onnx`

Это **модель для serving внутри Triton**.

### Файлы:
- `config.pbtxt`  
  Triton-конфигурация модели.

- `1/model.onnx`  
  Активная ONNX-модель, которую Triton реально загружает.

---

## `/home/mluser/ml-platform/scripts`

### Файлы:
- `reload_incident_severity_model.sh`  
  Копирует active ONNX в Triton repository, делает rollout/restart и проверяет готовность модели.

- `rollback_incident_severity_model.sh`  
  Откатывает active модель из backup и перезагружает Triton.

---

## `/home/mluser/ml-platform/archive`

Это **архив старых файлов**, чтобы не путаться.

### Важно:
Архив сейчас **не участвует** в активном ML pipeline.

---

## 4. Рабочая цепочка по шагам

### Обучение baseline
1. `generate_incident_dataset.py`
2. `train_incident_severity_v3.py`

### Inference
1. API принимает incident
2. `feature_builder.py` строит вектор
3. `triton_severity_client.py` / `api/triton_client.py` отправляет запрос в Triton
4. Triton возвращает `label` + `probabilities`
5. API добавляет:
   - severity_label
   - confidence
   - recommended_action
   - root_cause_hint
   - page_oncall
6. событие пишется в `live_incident_events.jsonl`

### Feedback / retraining
1. оператор отправляет feedback
2. feedback пишется в `incident_feedback.jsonl`
3. `build_retraining_dataset.py` собирает новый dataset
4. `retrain_incident_severity.py` обучает candidate model
5. `compare_model_versions.py` сравнивает baseline и retrained
6. `promote_retrained_model.py` делает promote
7. `reload_incident_severity_model.sh` обновляет Triton

---

## 5. На что смотреть в первую очередь

Если ты хочешь понимать проект без каши, смотри в таком порядке:

1. `PROJECT_MAP.md`
2. `api/main.py`
3. `aiops/inference/feature_builder.py`
4. `aiops/inference/triton_severity_client.py`
5. `aiops/training/train_incident_severity_v3.py`
6. `aiops/training/retrain_incident_severity.py`
7. `aiops/training/promote_retrained_model.py`
8. `scripts/reload_incident_severity_model.sh`
9. `triton/models/incident_severity_onnx/config.pbtxt`

---

## 6. Что считать текущей целью

Текущая цель не “всё сразу”, а вот такая:

**Сделать стабильный и понятный ML-контур:**
- train
- serve
- score
- feedback
- retrain
- promote
- reload
- rollback

Когда это стабильно и понятно — идём в псевдо-прод и chaos engineering.
