# Quality Eval Summary — llama-server 1.2.0 — Inkling-2-Mini-IQ4_NL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T13:55:52+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--ggml-org--Inkling-2-Mini-GGUF/snapshots/0bdc580634ceac4c4d921f452777bf44228de9af/Inkling-2-Mini-IQ4_NL.gguf`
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
| `code_lru_cache` | `coding` | **PASS** | ok | 27.22 | 530 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 34.11 | 648 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** |     got = eval_expr(expr) |           ^^^^^^^^^ | NameError: name 'eval_expr' is not defined | 258.62 | 4096 | `length` |
| `code_topo_sort` | `coding` | **PASS** | ok | 131.01 | 2243 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 187.60 | 2956 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 39.22 | 727 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 16.89 | 335 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (75 words) | 138.98 | 2242 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 13.33 | 262 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 11.27 | 210 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 265.65 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 51.49 | 935 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 44.60 | 783 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 29.70 | 566 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 19.59 | 360 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 42.51 | 750 | `stop` |
