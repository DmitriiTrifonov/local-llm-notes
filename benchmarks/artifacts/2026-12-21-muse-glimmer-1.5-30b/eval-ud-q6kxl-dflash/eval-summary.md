# Quality Eval Summary — llama-server 1.2.0 — Muse-Glimmer-1.5-30B-UD-Q6_K_XL + DFlash-2 (q8_0 KV)

- **Date:** `2026-12-21T21:54:27+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Muse-Glimmer-1.5-30B-GGUF/snapshots/3fd47b689ebdc2e160b537717cae869a85e1811a/Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf`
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
| `code_lru_cache` | `coding` | **PASS** | ok | 70.96 | 1835 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 83.79 | 1750 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 138.39 | 3869 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 73.41 | 1324 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 183.36 | 3431 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 46.78 | 1196 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 10.49 | 375 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (62 words) | 56.25 | 1392 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 9.66 | 392 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 8.59 | 317 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 148.86 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 32.81 | 845 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 31.24 | 990 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 38.93 | 1013 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 17.35 | 527 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 17.76 | 710 | `stop` |
