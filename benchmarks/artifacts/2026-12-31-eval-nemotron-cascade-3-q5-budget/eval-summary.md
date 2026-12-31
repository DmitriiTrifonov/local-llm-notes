# Quality Eval Summary — nemotron-cascade-3-q5-budget

- **Date:** `2026-12-31T10:47:09+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `Nemotron-Labs-Cascade-3-30B-A3B-Q5_K_M`
- **Params:** `max_tokens=3072`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **13 / 16 (81.2%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 5 | 6 | 83.3% |
| `ifeval` | 3 | 4 | 75.0% |
| `math_logic` | 3 | 4 | 75.0% |
| `extraction` | 2 | 2 | 100.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 19.82 | 1307 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 25.94 | 1734 | `stop` |
| `code_expr_eval` | `coding` | **FAIL** |     got = eval_expr(expr) |           ^^^^^^^^^ | NameError: name 'eval_expr' is not defined | 45.16 | 3072 | `length` |
| `code_topo_sort` | `coding` | **PASS** | ok | 45.29 | 3068 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 39.03 | 2651 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 13.46 | 898 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 10.43 | 696 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **FAIL** | expected 5 non-empty lines (4 bullets + Итог:), got 0 | 45.33 | 3072 | `length` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 8.74 | 584 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 6.24 | 406 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 45.59 | 3072 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 8.00 | 527 | `stop` |
| `logic_constraints` | `math_logic` | **PASS** | ok | 13.93 | 935 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 13.37 | 900 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 9.21 | 609 | `stop` |
| `extract_config_diff` | `extraction` | **PASS** | ok | 10.62 | 708 | `stop` |
