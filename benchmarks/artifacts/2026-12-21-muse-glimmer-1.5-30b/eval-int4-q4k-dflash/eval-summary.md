# Quality Eval Summary — llama-server 1.2.0 — Muse-Glimmer-1.5-30B-INT4-Q4_K + DFlash-2 (q8_0 KV)

- **Date:** `2026-12-21T21:33:24+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/916bf4e6737f6e99751310a7d4c569f21da516aa/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`
- **Params:** `max_tokens=4096`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **14 / 16 (87.5%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 5 | 6 | 83.3% |
| `ifeval` | 4 | 4 | 100.0% |
| `math_logic` | 3 | 4 | 75.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 46.14 | 1412 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 42.34 | 1238 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** |     if idx < n and s[idx] == "*": |        ^^^ | UnboundLocalError: cannot access local variable 'idx' where it is not associated with a value | 133.78 | 3702 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 65.56 | 1543 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 148.08 | 3309 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 45.62 | 1170 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 14.37 | 538 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (68 words) | 88.56 | 2511 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 7.26 | 378 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 8.49 | 327 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 100.16 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 31.90 | 908 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 24.15 | 898 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 23.41 | 749 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 12.04 | 559 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 23.19 | 942 | `stop` |
