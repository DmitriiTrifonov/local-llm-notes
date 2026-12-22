# Quality Eval Summary — llama-server 1.2.0 — gemma-4-31B-it-UD-Q4_K_XL + MTP (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T13:16:16+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--gemma-4-31B-it-GGUF/snapshots/c1ac76e99d5513b141e8adde7288b85c3f9c32ec/gemma-4-31B-it-UD-Q4_K_XL.gguf`
- **Params:** `max_tokens=4096`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **13 / 16 (81.2%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 5 | 6 | 83.3% |
| `ifeval` | 4 | 4 | 100.0% |
| `math_logic` | 2 | 4 | 50.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 40.03 | 1064 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 34.15 | 977 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** | forbidden eval/exec/compile used | 45.18 | 1208 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 55.04 | 1475 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 33.35 | 889 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 33.64 | 947 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 27.53 | 796 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (67 words) | 126.37 | 3484 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 17.92 | 510 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 13.28 | 355 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 148.48 | 4096 | `length` |
| `math_bayes` | `math_logic` | **FAIL** | missing 'FINAL: a/b' | 150.59 | 4096 | `length` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 39.23 | 1067 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 84.00 | 2346 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 21.52 | 616 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 26.36 | 777 | `stop` |
