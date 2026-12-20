---
title: "Офлайн Eval-набор качества v1 (16 автопроверяемых задач)"
date: 2026-12-20
tags: [prompts, evals, quality, coding, ifeval, russian]
---

# Eval Suite v1: Практическая оценка качества локальных LLM

Воспроизводимый офлайн-набор из **16 задач** с полностью автоматической проверкой (без субъективной оценки «на глаз»). Запускается единым stdlib-раннером [eval-quality-suite.py](../configs/eval-quality-suite.py) против любого локального OpenAI-compatible сервера (`127.0.0.1`).

## Категории и состав задач

| Категория | Кол-во | Задачи | Метод автопроверки |
| --- | ---: | --- | --- |
| **Coding (Python + SQL)** | 6 | `code_lru_cache`, `code_merge_intervals`, `code_expr_eval`, `code_topo_sort`, `code_bugfix_billing`, `code_sql_analytics` | Исполнение кода в изолированном subprocess (unit-тесты, проверка запрета `eval`) и выполнение SQL в in-memory `sqlite3` |
| **Instruction Following (IFEval)** | 4 | `ifeval_strict_json`, `ifeval_russian_constraints`, `ifeval_csv_transform`, `ifeval_tool_call` | Строгий парсинг raw JSON/CSV без обёрток, проверка ограничений на русском (буллиты, число слов, стоп-слова, обязательная фраза), валидация схемы tool-вызова |
| **Math & Logic** | 4 | `math_combinatorics`, `math_bayes`, `logic_constraints`, `logic_code_trace` | Сверка точного целочисленного/дробного ответа, единственного решения логической сетки и точного трейса Python-кода |
| **Extraction & Diff** | 2 | `extract_ru_spec`, `extract_config_diff` | Извлечение 5 точных фактов из плотного русского ТЗ без галлюцинаций и точный структурный diff двух конфигов |

## Параметры прогона по умолчанию

- `temperature = 0.0` (детерминированный вывод).
- `max_tokens = 3072` (достаточный бюджет, чтобы thinking-модели вроде `Qwen4-35B-A3B` успели завершить `reasoning_content` и выдать финальный `content`).
- Только loopback (`127.0.0.1` / `localhost` / `::1`), 0 внешних зависимостей.

## Запуск и самопроверка

```bash
# Проверка корректности всех эталонных решений и верификаторов (без LLM)
python3 configs/eval-quality-suite.py --self-test

# Прогон против локального сервера
python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 (UD-Q4_K_XL)" \
  --out-dir benchmarks/artifacts/YYYY-MM-DD-eval-run
```
