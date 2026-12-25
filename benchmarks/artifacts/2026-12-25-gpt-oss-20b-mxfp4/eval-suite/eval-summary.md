# Quality Eval Summary — gpt-oss-20b MXFP4 (llama.cpp 1.2.0)

- **Date:** `2026-12-25T23:10:49+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf`
- **Params:** `max_tokens=3072`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **15 / 16 (93.8%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 6 | 6 | 100.0% |
| `ifeval` | 4 | 4 | 100.0% |
| `math_logic` | 3 | 4 | 75.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 6.75 | 556 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 8.48 | 717 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 24.25 | 2080 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 7.72 | 662 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 16.66 | 1413 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 7.85 | 645 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 5.70 | 462 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (58 words) | 9.89 | 807 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 3.56 | 278 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 2.39 | 176 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 37.59 | 3072 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 8.09 | 663 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 11.77 | 952 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 7.14 | 571 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 3.67 | 285 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 7.39 | 595 | `stop` |
