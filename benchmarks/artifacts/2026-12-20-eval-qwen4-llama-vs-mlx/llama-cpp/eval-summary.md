# Quality Eval Summary — llama-server 1.2.0 — Qwen4-35B-A3B-UD-Q4_K_XL (q8_0 KV)

- **Date:** `2026-12-20T20:38:41+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL`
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
| `code_lru_cache` | `coding` | **PASS** | ok | 24.67 | 1373 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 17.25 | 964 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 43.30 | 2369 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 12.04 | 649 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 19.22 | 1072 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 7.98 | 429 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 4.15 | 215 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (81 words) | 17.20 | 955 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 3.78 | 194 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 1.52 | 68 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 74.59 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 9.89 | 548 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 5.34 | 267 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 12.47 | 661 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 2.70 | 127 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 6.50 | 333 | `stop` |
