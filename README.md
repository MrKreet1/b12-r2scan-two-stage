# B12 ORCA Campaign

Репозиторий содержит генератор и результаты двухэтапной кампании ORCA для нейтрального кластера `B12`.

Основные документы:

- [METHODS.md](METHODS.md) — методика, вычислительные условия и воспроизводимость
- [REPORT.md](REPORT.md) — научный отчет по результатам и итоговые выводы

## Структура проекта

- `make_b12_campaign.py` — генерация рабочей кампании расчетов
- `B12_ORCA_campaign_v1/` — рабочая папка кампании
- `report_generation.py` — генерация графиков, итоговых таблиц и изображений структур
- `report_assets/` — уже сгенерированные графики, `.xyz` и таблицы для отчета
- `run_all.sh` — полный сценарий `stage1 -> stage2 -> report assets`

Ключевые подкаталоги рабочей кампании:

```text
B12_ORCA_campaign_v1/
  configs/
  stage1/
    jobs/
    results/
    scripts/
  stage2/
    jobs/
    results/
    scripts/
```

## Быстрый запуск

### 1. Сгенерировать кампанию

```bash
python3 make_b12_campaign.py
```

### 2. Запустить Stage 1

```bash
cd B12_ORCA_campaign_v1/stage1
ORCA_BIN=/opt/orca/orca WORKERS=2 bash scripts/run_stage1_parallel_safe.sh | tee stage1_run.log
```

### 3. Подготовить и запустить Stage 2

```bash
cd ../..
python3 B12_ORCA_campaign_v1/stage2/scripts/generate_stage2_from_stage1.py

cd B12_ORCA_campaign_v1/stage2
ORCA_BIN=/opt/orca/orca WORKERS=2 bash scripts/run_stage2_parallel_safe.sh | tee stage2_run.log
```

### 4. Перегенерировать графики и отчетные артефакты

```bash
python3 report_generation.py
```

## Полный прогон

Если кампания запускается с нуля на Linux-сервере, можно использовать:

```bash
ORCA_BIN=/opt/orca/orca WORKERS=2 bash run_all.sh
```

## Зависимости

Python-зависимости для генерации графиков перечислены в [requirements.txt](requirements.txt).

```bash
pip install -r requirements.txt
```

## Уже подготовленные артефакты

- [Графики](report_assets/figures)
- [Структуры `.xyz`](report_assets/structures)
- [Таблицы для отчета и диплома](report_assets/tables)

## Коротко о результате

В рамках текущего пространства поиска и используемого уровня теории лучшим подтвержденным минимумом оказался синглетный изомер семейства `double_ring_6_6` с энергией `-297.805238844346 Eh`. Подробный разбор, графики и таблицы приведены в [REPORT.md](REPORT.md).
