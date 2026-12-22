# Quality Eval Summary — llama-server 1.2.0 — Qwen3.6-35B-A3B-UD-Q4_K_XL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T16:16:31+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Qwen3.6-35B-A3B-GGUF/snapshots/a483e9e6cbd595906af30beda3187c2663a1118c/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`
- **Params:** `max_tokens=4096`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **8 / 16 (50.0%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 2 | 6 | 33.3% |
| `ifeval` | 3 | 4 | 75.0% |
| `math_logic` | 1 | 4 | 25.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **FAIL** |     c = LRUCache(2) |         ^^^^^^^^ | NameError: name 'LRUCache' is not defined | 70.08 | 4096 | `length` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 60.31 | 3734 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** |     got = eval_expr(expr) |           ^^^^^^^^^ | NameError: name 'eval_expr' is not defined | 64.53 | 4096 | `length` |
| `code_topo_sort` | `coding` | **FAIL** |     assert lex_toposort(["c", "a", "b"], [("b", "a")]) == ["b", "a", "c"] |            ^^^^^^^^^^^^ | NameError: name 'lex_toposort' is not defined | 66.50 | 4096 | `length` |
| `code_bugfix_billing` | `coding` | **FAIL** |     assert calculate_total_cents(items, coupons) == 1800 |            ^^^^^^^^^^^^^^^^^^^^^ | NameError: name 'calculate_total_cents' is not defined | 63.52 | 4096 | `length` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 51.59 | 3338 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 30.64 | 1894 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **FAIL** | expected 5 non-empty lines (4 bullets + Итог:), got 1 | 63.50 | 4096 | `length` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 18.77 | 1219 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 3.91 | 240 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 65.32 | 4096 | `length` |
| `math_bayes` | `math_logic` | **FAIL** | missing 'FINAL: a/b' | 63.46 | 4096 | `length` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 36.26 | 2337 | `stop` |
| `logic_code_trace` | `math_logic` | **FAIL** | missing 'FINAL: [...]' | 62.09 | 4096 | `length` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 19.75 | 1216 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 29.64 | 1923 | `stop` |
