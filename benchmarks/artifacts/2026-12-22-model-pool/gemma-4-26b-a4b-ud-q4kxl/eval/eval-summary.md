# Quality Eval Summary — llama-server 1.2.0 — gemma-4-26B-A4B-it-UD-Q4_K_XL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T12:21:11+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/c099eb48e663fd284577b04978a94ffccb261841/gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf`
- **Params:** `max_tokens=4096`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **10 / 16 (62.5%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 4 | 6 | 66.7% |
| `ifeval` | 3 | 4 | 75.0% |
| `math_logic` | 1 | 4 | 25.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 45.37 | 2280 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 29.65 | 1522 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** |     got = eval_expr(expr) |           ^^^^^^^^^ | NameError: name 'eval_expr' is not defined | 89.33 | 4096 | `length` |
| `code_topo_sort` | `coding` | **PASS** | ok | 80.02 | 3904 | `stop` |
| `code_bugfix_billing` | `coding` | **FAIL** |     assert calculate_total_cents(items, coupons) == 1800 |            ^^^^^^^^^^^^^^^^^^^^^ | NameError: name 'calculate_total_cents' is not defined | 86.27 | 4096 | `length` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 54.07 | 2681 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 36.39 | 1876 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **FAIL** | expected 5 non-empty lines (4 bullets + Итог:), got 0 | 83.45 | 4096 | `length` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 10.21 | 535 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 4.34 | 222 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 83.15 | 4096 | `length` |
| `math_bayes` | `math_logic` | **FAIL** | missing 'FINAL: a/b' | 82.87 | 4096 | `length` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 42.61 | 2218 | `stop` |
| `logic_code_trace` | `math_logic` | **FAIL** | missing 'FINAL: [...]' | 84.45 | 4096 | `length` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 17.58 | 891 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 25.15 | 1281 | `stop` |
