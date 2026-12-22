# Quality Eval Summary — Strata 0.1.85-metal — Qwen3.8-Flash-Next Gyro-S (STRATA_METAL_STREAM=1, no-spec, int8 KV)

- **Date:** `2026-12-22T17:17:09+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `qwen3.8-flash-next-gyro-s`
- **Params:** `max_tokens=4096`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **13 / 16 (81.2%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 5 | 6 | 83.3% |
| `ifeval` | 3 | 4 | 75.0% |
| `math_logic` | 3 | 4 | 75.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 13.52 | 422 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 98.06 | 3367 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** |     token = tokens[pos] |                    ^^^ | UnboundLocalError: cannot access local variable 'pos' where it is not associated with a value | 108.55 | 3649 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 98.74 | 3345 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 98.67 | 3308 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 47.37 | 1636 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 6.79 | 238 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **FAIL** | missing exact phrase 'Flash Attention' | 55.22 | 3208 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 8.11 | 250 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 4.69 | 143 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | got 66, expected 67 | 106.65 | 3707 | `stop` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 24.04 | 826 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 16.56 | 553 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 14.96 | 525 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 5.25 | 158 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 11.02 | 344 | `stop` |
