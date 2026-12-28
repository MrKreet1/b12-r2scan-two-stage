# Структура данных

Где в репозитории лежат расчёты, как называются задачи и файлы, что записано в каждой колонке сводных таблиц. Нужен тем, кто хочет найти конкретный расчёт или обработать результаты своим скриптом.

## Папки

```text
make_b12_campaign.py            генератор задач и скриптов этапов
run_all.sh                      запуск всего расчёта
report_generation.py            графики, структуры и таблицы для отчёта
B12_ORCA_campaign_v1/
  configs/                      stage1_config.json, stage2_config.json
  stage1/
    jobs/job-0001 … job-0135/   задачи первого этапа
    results/                    summary.csv, top_finished.csv, best_stage1.json
    scripts/                    run_stage1_parallel_safe.sh, summarize_stage1.py
    stage1_run.log
  stage2/
    jobs/validate-…/            12 задач второго этапа
    results/                    summary.csv, validated_minima.csv, best_verified_minimum.json
    scripts/                    generate_stage2_from_stage1.py, run_stage2_parallel_safe.sh, summarize_stage2.py
    stage2_run.log
report_assets/
  figures/  structures/  tables/
```

Папки, настройки, скрипты и входные файлы первого этапа в `B12_ORCA_campaign_v1/` создаёт `make_b12_campaign.py`, задачи второго этапа создаёт `generate_stage2_from_stage1.py`. Файл `stage1_run.log` в корне репозитория пустой.

## Имена задач

Задачи первого этапа нумеруются подряд: сначала мотив, внутри него расстояние, внутри расстояния мультиплетность `1`, `3`, `5`.

| Мотив | Номера задач |
|---|---|
| `linear_chain` | `job-0001`–`job-0015` |
| `zigzag_chain` | `job-0016`–`job-0030` |
| `ring12` | `job-0031`–`job-0045` |
| `double_ring_6_6` | `job-0046`–`job-0060` |
| `hexagonal_prism` | `job-0061`–`job-0075` |
| `planar_grid_3x4` | `job-0076`–`job-0090` |
| `bowl_grid_3x4` | `job-0091`–`job-0105` |
| `icosahedron` | `job-0106`–`job-0120` |
| `cuboctahedron` | `job-0121`–`job-0135` |

Внутри мотива на каждое расстояние (`1.5`, `1.7`, `1.9`, `2.1`, `2.3` Å) приходится три задачи. Например, `job-0049` это `double_ring_6_6`, расстояние `1.7`, синглет. Параметры любой задачи записаны в её `metadata.json`.

Имя задачи второго этапа: `validate-<место>-<исходная задача>`. `validate-007-job-0071` означает седьмое место в `top_finished.csv`, геометрия взята из `job-0071`.

## Файлы в папке задачи

| Файл | Что в нём |
|---|---|
| `input.inp` | входной файл ORCA |
| `metadata.json` | параметры задачи: `job_id`, `template`, `distance_angstrom`, `multiplicity`; на втором этапе ещё `source_stage1_job_id` |
| `input.xyz` | итоговая геометрия. До запуска первого этапа здесь лежат стартовые координаты, ORCA заменяет их результатом оптимизации и во второй строке пишет энергию. У задач с ошибкой SCF это последняя записанная геометрия, энергии во второй строке нет |
| `start.xyz` | только второй этап: геометрия, с которой начинается расчёт, копия `input.xyz` исходной задачи |
| `input_trj.xyz` | все шаги оптимизации подряд. Первый кадр на первом этапе совпадает со стартовым мотивом, последний с итоговой геометрией |
| `output.out` | текстовый вывод ORCA |
| `input.property.txt` | свойства по шагам в формате ORCA: разделы `$Calculation_Status`, `$Geometry`, заселённости и другие |
| `input.gbw` | орбитали, двоичный файл |
| `input.opt` | состояние оптимизатора |
| `input.engrad` | энергия и градиент последнего шага |
| `input.hess` | только второй этап: матрица Гессе из `NumFreq` |
| `input.densities`, `input.densitiesinfo` | электронные плотности |
| `input.bibtex` | список ссылок, который предлагает ORCA |
| `input.carthess` | декартова матрица Гессе оптимизатора. Есть в 37 папках первого этапа: у 26 задач, дошедших до предела в 50 циклов, и у 11 с ошибкой SCF |
| `input.*.tmp`, `input.bas0`–`input.bas5`, `input.hostnames` | временные файлы ORCA, остались в папках 11 задач с ошибкой SCF. `input.B.24.tmp` есть в 27 папках, в том числе у завершившихся задач |

У 11 задач с ошибкой SCF нет `input.engrad` и `input.bibtex`.

## Файлы настроек

`B12_ORCA_campaign_v1/configs/stage1_config.json`:

| Ключ | Значение | Что задаёт |
|---|---|---|
| `system_name` | `B12 neutral cluster broad scan` | название, в расчёте не используется |
| `charge` | `0` | заряд; читается при создании задач второго этапа |
| `multiplicities` | `[1, 3, 5]` | мультиплетности первого этапа |
| `distances_angstrom` | `[1.5, 1.7, 1.9, 2.1, 2.3]` | стартовые расстояния |
| `maxcore_mb` | `2500` | память на процесс, МБ |
| `method_line` | `! r2SCAN-3c TightSCF Opt` | первая строка входного файла |

`B12_ORCA_campaign_v1/configs/stage2_config.json`:

| Ключ | Значение | Что задаёт |
|---|---|---|
| `top_n_from_stage1` | `12` | сколько лучших задач первого этапа идёт на второй |
| `maxcore_mb` | `2500` | память на процесс, МБ |
| `method_line` | `! r2SCAN-3c TightSCF TightOpt NumFreq` | первая строка входного файла |
| `imaginary_threshold_cm1` | `-20.0` | частоты ниже этого значения считаются мнимыми |

Оба файла генератор записывает из словарей `STAGE1_CONFIG` и `STAGE2_CONFIG` в начале `make_b12_campaign.py` и при повторном запуске перезаписывает. Задачи первого этапа он строит по этим словарям, а не по JSON, поэтому менять параметры первого этапа нужно в скрипте. `stage2_config.json` читают скрипты второго этапа, его можно править на месте.

## Сводки первого этапа

`B12_ORCA_campaign_v1/stage1/results/summary.csv`, 135 строк, по одной на задачу:

| Колонка | Что в ней |
|---|---|
| `job_id` | имя задачи |
| `template` | стартовый мотив |
| `distance_angstrom` | стартовое расстояние, Å |
| `multiplicity` | мультиплетность |
| `status` | `finished`, если в `output.out` есть `ORCA TERMINATED NORMALLY`, иначе `failed`. В репозитории 124 и 11. Сходимость геометрии этот статус не отражает, см. [methodology.md](methodology.md#ограничения) |
| `energy_hartree` | последняя `FINAL SINGLE POINT ENERGY` из вывода, Eh. Заполнена и у задач со статусом `failed`: это энергия последнего шага оптимизации, который успел завершиться |
| `output_path` | путь к `output.out` в том виде, в каком его записал скрипт на машине, где шёл расчёт. В репозитории этот файл лежит в `B12_ORCA_campaign_v1/stage1/jobs/<job_id>/output.out` |

`top_finished.csv`, 124 строки: только задачи со статусом `finished`, по возрастанию энергии. Колонки `job_id`, `template`, `distance_angstrom`, `multiplicity`, `energy_hartree`, `output_path` те же, и ещё две:

| Колонка | Что в ней |
|---|---|
| `rank` | место по энергии, с 1 |
| `rel_kcal_mol` | энергия относительно первой строки, ккал/моль: разность в Eh, умноженная на `627.509474` |

`best_stage1.json`: первая строка рейтинга с теми же полями, что в `summary.csv`.

## Сводки второго этапа

`B12_ORCA_campaign_v1/stage2/results/summary.csv`, 12 строк:

| Колонка | Что в ней |
|---|---|
| `job_id` | имя задачи второго этапа |
| `source_stage1_job_id` | задача первого этапа, из которой взята геометрия |
| `template`, `distance_angstrom`, `multiplicity` | параметры исходной задачи |
| `status` | как на первом этапе |
| `energy_hartree` | последняя `FINAL SINGLE POINT ENERGY`, Eh |
| `lowest_frequency_cm1` | наименьшее из чисел с единицей `cm**-1` в выводе. В список частот ORCA входят шесть нулевых значений для сдвигов и вращений, поэтому у минимума здесь `0.000000`, а не низшая колебательная частота |
| `imaginary_count_below_threshold` | сколько частот ниже `imaginary_threshold_cm1` |
| `accepted_minimum` | `yes`, если статус `finished`, энергия прочитана и частот ниже порога нет; иначе `no` |
| `output_path` | путь к `output.out`, как в первом этапе |

`validated_minima.csv`, 9 строк: только принятые минимумы по возрастанию энергии. Колонки: `rank`, `job_id`, `source_stage1_job_id`, `template`, `distance_angstrom`, `multiplicity`, `energy_hartree`, `rel_kcal_mol` (от лучшего минимума), `lowest_frequency_cm1`, `output_path`.

`best_verified_minimum.json`: строка лучшего принятого минимума с полями `summary.csv` второго этапа.

## Журналы запуска

`stage1/stage1_run.log` и `stage2/stage2_run.log` содержат то, что печатали скрипты запуска: путь к ORCA, число одновременных задач (`WORKERS=8` на первом этапе и `WORKERS=4` на втором), строку `=== Running <задача> ===` для каждой задачи и имена записанных сводок.

## Материалы отчёта

Папку `report_assets/` целиком создаёт `report_generation.py` из четырёх сводных таблиц и файлов `input_trj.xyz` второго этапа.

| Файл в `figures/` | Что на рисунке |
|---|---|
| `stage1_motif_outcomes.png` | число завершившихся и остановившихся задач по мотивам |
| `stage1_best_energy_by_template.png` | лучшая энергия каждого мотива относительно общего минимума |
| `stage1_energy_vs_distance.png` | лучшая энергия мотива при каждом стартовом расстоянии |
| `stage1_top10.png` | первые десять строк `top_finished.csv` |
| `stage2_validated_minima.png` | относительные энергии принятых минимумов |
| `relative_energy_vs_template.png` | лучшая структура каждого из четырёх семейств второго этапа с пометкой `minimum` или `rejected` |
| `best_minimum.png`, `hexagonal_prism.png`, `bowl_grid_3x4.png`, `planar_grid_3x4_rejected.png` | изображения структур |

В `structures/` лежат четыре геометрии `.xyz` с теми же именами: последний кадр `input_trj.xyz` задач `validate-001-job-0049`, `validate-007-job-0071`, `validate-009-job-0091` и `validate-004-job-0088`. Вторая строка файла: имя задачи, мотив, мультиплетность и энергия.

| Файл в `tables/` | Колонки |
|---|---|
| `thesis_summary_table.csv` | `rank`, `family`, `multiplicity`, `energy_hartree`, `delta_e_kcal_mol`, `imaginary_modes_below_threshold`, `conclusion`; четыре строки, по лучшей структуре семейства |
| `stage1_failed_jobs_classification.csv` | `job_id`, `template`, `distance_angstrom`, `multiplicity`, `terminal_cause`, `category`, `supporting_diagnostics`; 11 задач с ошибкой SCF |
| `stage1_failed_jobs_summary.csv` | `category`, `count`, `note`; число остановившихся задач по мотивам, мультиплетностям и расстояниям |

Тексты в колонках `terminal_cause`, `category` и `supporting_diagnostics` вписаны в `report_generation.py` вручную для конкретных номеров задач, из вывода ORCA они не читаются.
