# Quality Eval Summary — Devstral Small 2 24B UD-Q4_K_XL (llama.cpp 1.2.0)

- **Date:** `2026-12-25T23:33:09+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Devstral-Small-2-24B-Instruct-2512-GGUF/snapshots/6e458b8add42681bfd023de5eab93637694aaf82/Devstral-Small-2-24B-Instruct-2512-UD-Q4_K_XL.gguf`
- **Params:** `max_tokens=3072`, `temperature=0.0`, `disable_thinking=False`
- **Overall Score:** **11 / 16 (68.8%)**

## По категориям

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 5 | 6 | 83.3% |
| `ifeval` | 3 | 4 | 75.0% |
| `math_logic` | 2 | 4 | 50.0% |
| `extraction` | 1 | 2 | 50.0% |

## По задачам

| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |
| --- | --- | :---: | --- | ---: | ---: | --- |
| `code_lru_cache` | `coding` | **PASS** | ok | 24.07 | 429 | `stop` |
| `code_merge_intervals` | `coding` | **PASS** | ok | 13.56 | 235 | `stop` |
| `code_expr_eval` | `coding` | **PASS** | ok | 33.84 | 606 | `stop` |
| `code_topo_sort` | `coding` | **FAIL** |     assert lex_toposort(["c", "a", "b"], [("b", "a")]) == ["b", "a", "c"] |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ | AssertionError | 14.23 | 254 | `stop` |
| `code_bugfix_billing` | `coding` | **PASS** | ok | 13.00 | 219 | `stop` |
| `code_sql_analytics` | `coding` | **PASS** | ok | 10.28 | 177 | `stop` |
| `ifeval_strict_json` | `ifeval` | **PASS** | ok | 5.28 | 86 | `stop` |
| `ifeval_russian_constraints` | `ifeval` | **FAIL** | word count=102, expected 45..95 | 13.41 | 233 | `stop` |
| `ifeval_csv_transform` | `ifeval` | **PASS** | ok | 4.67 | 75 | `stop` |
| `ifeval_tool_call` | `ifeval` | **PASS** | ok | 3.92 | 61 | `stop` |
| `math_combinatorics` | `math_logic` | **FAIL** | missing 'FINAL: <int>' | 171.70 | 3072 | `length` |
| `math_bayes` | `math_logic` | **PASS** | ok (96/341) | 68.13 | 1225 | `stop` |
| `logic_constraints` | `math_logic` | **FAIL** | got {'Алиса': {'engine': 'vLLM', 'quant': 'Q8'}, 'Борис': {'engine': 'llama.cpp', 'quant': 'Q5'}, 'Вера': {'engine': 'Strata', 'quant': 'Q6'}, 'Глеб': {'engine': 'MLX', 'quant': 'Q4'}} | 5.48 | 88 | `stop` |
| `logic_code_trace` | `math_logic` | **PASS** | ok | 40.37 | 716 | `stop` |
| `extract_ru_spec` | `extraction` | **PASS** | ok | 4.75 | 70 | `stop` |
| `extract_config_diff` | `extraction` | **FAIL** | got {'changed': ['cache_type_k', 'ctx_size', 'port', 'threads'], 'added_in_b': ['no_mmproj'], 'removed_in_b': []}, expected {'changed': ['cache_type_k', 'ctx_size', 'port', 'threads'], 'added_in_b': ['no_mmproj'], 'removed_in_b': ['verbose']} | 3.03 | 44 | `stop` |
