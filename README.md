<div align="center">

# Кластер B12 в ORCA: двухэтапный поиск структур на r2SCAN-3c

![ORCA 6.1.1](https://img.shields.io/badge/ORCA-6.1.1-1f6feb?style=flat-square) ![r2SCAN-3c](https://img.shields.io/badge/r2SCAN--3c-8250df?style=flat-square) ![NumFreq](https://img.shields.io/badge/NumFreq-8250df?style=flat-square) ![Python 3](https://img.shields.io/badge/Python-3-3776AB?style=flat-square&logo=python&logoColor=white) ![Bash](https://img.shields.io/badge/Bash-4EAA25?style=flat-square&logo=gnubash&logoColor=white)

[Документация](#документация) · [Результаты](#результаты) · [Что в репозитории](#что-в-репозитории) · [Как повторить](#как-повторить) · [Ограничения](#ограничения)

</div>

Генератор расчётов и результаты двухэтапного поиска низкоэнергетических структур нейтрального кластера `B12` в ORCA 6.1.1. На первом этапе оптимизируются 135 стартовых структур (`r2SCAN-3c TightSCF Opt`). На втором 12 лучших оптимизируются повторно с расчётом частот (`r2SCAN-3c TightSCF TightOpt NumFreq`).

Лучший подтверждённый минимум: синглет семейства `double_ring_6_6` с энергией `-297.805238844346 Eh`.

![Лучший подтверждённый минимум](report_assets/figures/best_minimum.png)

## Документация

| Документ | О чём |
|---|---|
| [Методика расчёта](docs/methodology.md) | Входные файлы ORCA, стартовые мотивы, пороги сходимости и отбор минимумов |
| [Структура данных](docs/data-format.md) | Папки, имена задач, файлы ORCA и колонки сводных таблиц |
| [Как повторить расчёт](docs/reproduce.md) | Порядок запуска, время счёта и сверка с сохранёнными результатами |
| [METHODS](METHODS.md) | Общая схема расчёта и вычислительные условия |
| [REPORT](REPORT.md) | Отчёт с графиками, таблицами обоих этапов и разбором остановившихся задач |

## Результаты

| Ранг | Семейство | Мультиплетность | Энергия (Eh) | ΔE (kcal/mol) | Мнимые частоты | Вывод |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | `double_ring_6_6` | 1 | -297.805238844346 | 0.000 | 0 | наиболее вероятный глобальный кандидат |
| 2 | `hexagonal_prism` | 3 | -297.798427906135 | 4.274 | 0 | метастабильный изомер |
| 3 | `bowl_grid_3x4` | 1 | -297.796605739828 | 5.417 | 0 | метастабильный изомер |
| - | `planar_grid_3x4` | 1 | -297.803045126785 | 1.377 | 1 | отклонён после `NumFreq` |

Первый этап: 9 стартовых мотивов, 5 расстояний и 3 мультиплетности, всего 135 задач. Успешно завершились 124, в 11 не сошёлся SCF. На второй этап прошли 12 кандидатов: 9 подтверждены как минимумы, 3 отклонены. Минимумом считается структура, у которой нет частот ниже `-20 cm^-1`.

Все три отклонённые структуры относятся к `planar_grid_3x4`. После первого этапа они шли сразу за `double_ring_6_6`, на `2.63-4.35 kcal/mol` выше, но расчёт частот показал, что это седловые точки. У лучшей из них минимальная частота равна `-100.12 cm^-1`.

Три лучшие структуры `double_ring_6_6` получены из стартовых расстояний 1.5, 1.7 и 1.9 A и различаются не более чем на `0.000037 kcal/mol`.

Подробности:

- [REPORT.md](REPORT.md): отчёт с графиками, таблицами обоих этапов и разбором несошедшихся задач.
- [METHODS.md](METHODS.md): методика и условия расчёта.
- [validated_minima.csv](B12_ORCA_campaign_v1/stage2/results/validated_minima.csv): все девять подтверждённых минимумов.
- [report_assets/figures](report_assets/figures), [report_assets/structures](report_assets/structures), [report_assets/tables](report_assets/tables): графики, структуры `.xyz` и таблицы для отчёта.

## Что в репозитории

| Путь | Что внутри |
| --- | --- |
| `make_b12_campaign.py` | Создаёт папку `B12_ORCA_campaign_v1/` с входными файлами и скриптами обоих этапов |
| `B12_ORCA_campaign_v1/configs/` | Настройки этапов: `stage1_config.json` и `stage2_config.json` |
| `B12_ORCA_campaign_v1/stage1/` | Первый этап: расчёты в `jobs/`, сводные таблицы в `results/`, скрипты в `scripts/` |
| `B12_ORCA_campaign_v1/stage2/` | Второй этап, устроен так же |
| `report_generation.py` | Строит графики, таблицы и изображения структур |
| `report_assets/` | Результат работы `report_generation.py` |
| `run_all.sh` | Запускает оба этапа и сборку материалов отчёта |
| `requirements.txt` | Зависимости Python для графиков |

Стартовые мотивы: `linear_chain`, `zigzag_chain`, `ring12`, `double_ring_6_6`, `hexagonal_prism`, `planar_grid_3x4`, `bowl_grid_3x4`, `icosahedron`, `cuboctahedron`. Стартовые расстояния: `1.5`, `1.7`, `1.9`, `2.1`, `2.3 A`. Мультиплетности: `1`, `3`, `5`.

Сводные таблицы этапов:

- `B12_ORCA_campaign_v1/stage1/results/`: `summary.csv`, `top_finished.csv`, `best_stage1.json`;
- `B12_ORCA_campaign_v1/stage2/results/`: `summary.csv`, `validated_minima.csv`, `best_verified_minimum.json`.

## Как повторить

Нужны Linux, ORCA 6.1.1 и Python 3. Рекомендуемый сервер: 8 vCPU и 24 GB RAM. Каждая задача ORCA идёт на одном ядре, переменная `WORKERS` задаёт число одновременных задач.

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

То же одной командой:

```bash
ORCA_BIN=/opt/orca/orca WORKERS=2 bash run_all.sh
```

`run_all.sh` вызывает `make_b12_campaign.py` только если папки `B12_ORCA_campaign_v1/` ещё нет. Скрипты этапов пропускают задачи, которые уже завершились нормально, поэтому прерванный запуск можно продолжить.

Число кандидатов для второго этапа (`top_n_from_stage1`) и порог мнимых частот (`imaginary_threshold_cm1`) задаются в `B12_ORCA_campaign_v1/configs/stage2_config.json`.

## Ограничения

Результат относится к этому набору стартовых мотивов, расстояний и к уровню теории `r2SCAN-3c`. Глобальный минимум `B12` этим не доказан: `double_ring_6_6` остаётся наиболее вероятным кандидатом среди проверенных структур. При другой версии ORCA, другом наборе стартов или другом пороге мнимых частот список минимумов может измениться.

На первом этапе 26 из 124 завершившихся задач остановились на пределе в 50 циклов оптимизации, геометрия в них не сошлась. На втором этапе сошлись все 12 кандидатов. Подробности в [методике](docs/methodology.md).
