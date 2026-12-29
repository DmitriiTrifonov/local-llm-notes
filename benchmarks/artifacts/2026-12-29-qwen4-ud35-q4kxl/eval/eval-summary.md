# Quality Eval Summary — llama-server 1.2.0 (UD3.5 UD-Q4_K_XL)

- **Date:** `2026-12-29T09:13:36+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/b068eeccbecff93347583944ec4d42bca763b8ce/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf`
- **Params:** `max_tokens=4096`, `temperature=0.0`, `disable_thinking=False`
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
| `code_lru_cache` | `coding` | **PASS** | ok | 25.39 | 1220 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 16.23 | 767 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 52.09 | 2582 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 8.18 | 396 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 13.47 | 659 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 9.19 | 436 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 4.57 | 212 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (74 words) | 18.94 | 919 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 4.33 | 194 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 1.80 | 68 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 78.37 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 10.77 | 564 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 4.99 | 252 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 14.01 | 739 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 2.74 | 127 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 6.51 | 333 | `stop` |
