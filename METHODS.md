# METHODS

## Назначение

Этот документ описывает методику двухэтапного поиска низкоэнергетических структур нейтрального кластера `B12`, вычислительные условия, критерий отбора минимумов и порядок воспроизводимого повторения расчетов и отчетных артефактов.

## Вычислительные условия

| Параметр | Значение |
| --- | --- |
| Программа | ORCA `6.1.1` |
| Подтверждение версии | [пример output.out](B12_ORCA_campaign_v1/stage2/jobs/validate-006-job-0076/output.out) |
| Объект исследования | нейтральный кластер `B12` |
| Заряд | `0` |
| Мультиплетности | `1`, `3`, `5` |
| Уровень теории Stage 1 | `! r2SCAN-3c TightSCF Opt` |
| Уровень теории Stage 2 | `! r2SCAN-3c TightSCF TightOpt NumFreq` |
| Выделение памяти | `maxcore 2500 MB` на задачу |
| Рекомендуемый сервер | `8 vCPU`, `24 GB RAM` |
| Режим запуска | serial per job, parallel by campaign |
| Критерий истинного минимума | отсутствие частот ниже выбранного порога |
| Порог для отклонения по мнимым частотам | `-20 cm^-1` |

## Поисковое пространство

### Стартовые мотивы

- `linear_chain`
- `zigzag_chain`
- `ring12`
- `double_ring_6_6`
- `hexagonal_prism`
- `planar_grid_3x4`
- `bowl_grid_3x4`
- `icosahedron`
- `cuboctahedron`

### Стартовые параметры

| Параметр | Значение |
| --- | --- |
| Стартовые расстояния | `1.5`, `1.7`, `1.9`, `2.1`, `2.3 A` |
| Число мотивов | `9` |
| Число мультиплетностей | `3` |
| Число задач Stage 1 | `9 x 5 x 3 = 135` |
| Число кандидатов на Stage 2 | `12` |

## Логика двухэтапной схемы

### Stage 1

Первый этап предназначен для широкого структурного скрининга.

Основные задачи Stage 1:

- пройти широкий набор стартовых геометрий;
- получить оптимизированные структуры и их электронные энергии;
- отобрать низкоэнергетические кандидаты для дальнейшей проверки.

Используемый метод:

```text
! r2SCAN-3c TightSCF Opt
```

### Stage 2

Второй этап выполняет уточняющую оптимизацию и расчет частот только для лучших кандидатов Stage 1.

Основные задачи Stage 2:

- отделить истинные минимумы от седловых точек;
- исключить ложные минимумы, которые выглядят конкурентными по энергии, но имеют мнимые частоты;
- ранжировать только физически корректные минимумы.

Используемый метод:

```text
! r2SCAN-3c TightSCF TightOpt NumFreq
```

## Критерий минимума и допустимый порог мнимых частот

В этой работе структура считалась подтвержденным минимумом, если после расчета `NumFreq` не наблюдалось частот ниже `-20 cm^-1`.

Практический смысл этого порога:

- очень малые отрицательные частоты по модулю иногда возникают как численный шум;
- порог `-20 cm^-1` позволяет не считать такие пограничные артефакты полноценной мнимой модой;
- частоты ниже этого значения интерпретируются как признак того, что структура не является истинным минимумом.

Именно по этому критерию в Stage 2 были отклонены структуры семейства `planar_grid_3x4`.

## Файлы конфигурации

Основные параметры зафиксированы в:

- [stage1_config.json](B12_ORCA_campaign_v1/configs/stage1_config.json)
- [stage2_config.json](B12_ORCA_campaign_v1/configs/stage2_config.json)

Из этих файлов следует:

- `stage1` использует широкий скрининг по расстояниям и мультиплетностям;
- `stage2` берет `12` лучших кандидатов из `stage1`;
- `stage2` применяет порог `imaginary_threshold_cm1 = -20.0`.

## Структура папок и воспроизводимость

### Где лежат входные и выходные данные

| Что нужно | Где находится |
| --- | --- |
| Шаблоны и генерация кампании | `make_b12_campaign.py` |
| Конфиги кампании | `B12_ORCA_campaign_v1/configs/` |
| Входы и выходы Stage 1 | `B12_ORCA_campaign_v1/stage1/jobs/` |
| Сводка Stage 1 | `B12_ORCA_campaign_v1/stage1/results/summary.csv` |
| Топ завершенных Stage 1 | `B12_ORCA_campaign_v1/stage1/results/top_finished.csv` |
| Лучший результат Stage 1 | `B12_ORCA_campaign_v1/stage1/results/best_stage1.json` |
| Входы и выходы Stage 2 | `B12_ORCA_campaign_v1/stage2/jobs/` |
| Полная сводка Stage 2 | `B12_ORCA_campaign_v1/stage2/results/summary.csv` |
| Подтвержденные минимумы Stage 2 | `B12_ORCA_campaign_v1/stage2/results/validated_minima.csv` |
| Лучший подтвержденный минимум | `B12_ORCA_campaign_v1/stage2/results/best_verified_minimum.json` |

### Что делают основные скрипты

| Скрипт | Назначение |
| --- | --- |
| `make_b12_campaign.py` | генерация структуры кампании и входных файлов |
| `B12_ORCA_campaign_v1/stage1/scripts/run_stage1_parallel_safe.sh` | безопасный параллельный запуск Stage 1 |
| `B12_ORCA_campaign_v1/stage2/scripts/generate_stage2_from_stage1.py` | выбор лучших Stage 1-кандидатов и сборка Stage 2 |
| `B12_ORCA_campaign_v1/stage2/scripts/run_stage2_parallel_safe.sh` | запуск Stage 2 |
| `report_generation.py` | построение графиков, экспорт `.xyz`, создание таблиц для отчета |
| `run_all.sh` | полный конвейер от генерации кампании до отчетных артефактов |

## Как воспроизвести результат

### Полный путь

```bash
pip install -r requirements.txt
python3 make_b12_campaign.py

cd B12_ORCA_campaign_v1/stage1
ORCA_BIN=/opt/orca/orca WORKERS=2 bash scripts/run_stage1_parallel_safe.sh | tee stage1_run.log

cd ../..
python3 B12_ORCA_campaign_v1/stage2/scripts/generate_stage2_from_stage1.py

cd B12_ORCA_campaign_v1/stage2
ORCA_BIN=/opt/orca/orca WORKERS=2 bash scripts/run_stage2_parallel_safe.sh | tee stage2_run.log

cd ../..
python3 report_generation.py
```

### Короткий вариант

```bash
pip install -r requirements.txt
ORCA_BIN=/opt/orca/orca WORKERS=2 bash run_all.sh
```

## Генерация отчетных артефактов

`report_generation.py` автоматически создает:

- графики в [report_assets/figures](report_assets/figures)
- экспорт финальных структур в [report_assets/structures](report_assets/structures)
- итоговые таблицы для отчета и диплома в [report_assets/tables](report_assets/tables)

В частности, создаются:

- график числа успешных и failed-задач по мотивам;
- график лучших энергий по мотивам;
- график зависимости энергии от стартового расстояния;
- визуализация топ-10 Stage 1;
- визуализация validated minima Stage 2;
- сравнительная диаграмма `Relative energy vs template`;
- изображения ключевых структур `best_minimum`, `hexagonal_prism`, `bowl_grid_3x4`, `planar_grid_3x4_rejected`.

## Ограничения воспроизводимости

Для строгого повторения результата должны совпадать:

- версия ORCA;
- набор стартовых шаблонов;
- сетка расстояний и мультиплетностей;
- критерий фильтрации по мнимым частотам;
- режим запуска по памяти и числу параллельных задач.

Если изменить хотя бы один из этих параметров, итоговый набор низкоэнергетических структур может измениться.
