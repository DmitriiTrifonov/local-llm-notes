# Quality Eval Summary — llama-server-thinkingless-q4km

- **Date:** `2026-12-27T21:08:27+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--Ash-Eriga--Qwen4-35B-A3B-Thinkingless-GGUF/snapshots/4f624b20e33a5614135aa64fd6030f79f668e944/Qwen4-35B-A3B-Thinkingless-Q4_K_M.gguf`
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
| `code_lru_cache` | `coding` | **PASS** | ok | 14.04 | 864 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 12.14 | 806 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 33.99 | 2189 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 7.82 | 497 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 10.51 | 684 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 5.94 | 385 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 1.52 | 86 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (66 words) | 12.64 | 848 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 3.12 | 194 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 1.34 | 69 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 62.49 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 8.50 | 510 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 4.73 | 271 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 11.55 | 702 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 2.41 | 124 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 5.06 | 277 | `stop` |
