# Quality Eval Summary — mlx_lm.server PR #2140 — Qwen4-35B-A3B-4bit-text (mlx 0.33.0)

- **Date:** `2026-12-20T20:43:22+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `mlx-community/Qwen4-35B-A3B-4bit-text`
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
| `code_lru_cache` | `coding` | **PASS** | ok | 19.36 | 1099 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 11.70 | 768 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 13.47 | 915 | `stop` |
| `code_topo_sort` | `coding` | **PASS** | ok | 7.94 | 519 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 10.80 | 718 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 8.29 | 509 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 3.76 | 223 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **PASS** | ok (89 words) | 21.71 | 1179 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 3.65 | 202 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 2.74 | 112 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 71.91 | 4096 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 9.22 | 576 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 6.34 | 388 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 11.96 | 788 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 2.31 | 134 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 5.31 | 339 | `stop` |
