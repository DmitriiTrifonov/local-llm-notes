---
title: "ezh Task Run: <task-id> — <model>"
date: YYYY-MM-DD
ezh_task: "docs/tasks/01-project-search-replace.md"
ezh_base_commit: "<sha>"
ezh_end_commit: "<sha>"
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "llama.cpp 1.2.0 | Strata 0.1.85-metal | mlx_lm.server"
model: "<repo/model>"
quant: "<UD-Q4_K_XL | MXFP4 | 4bit-text>"
drafter: "none | MTP | DFlash-2"
ctx: 65536
kv_cache: "q8_0"
temp: 0.0
reasoning: "default | low | off | high"
harness: "ezh + pi v1.11.0"
status: "PASS | PARTIAL | FAIL | TIMEOUT"
time_budget_min: 30
tags: [benchmark, ezh, pi, real-task]
---

# `ezh` Task Run: `<ID>` — `<model>` (`<quant>`)

## 1. Паспорт настроек

| Параметр | Значение |
| --- | --- |
| Задача (`ezh`) | `docs/tasks/<id>-<slug>.md` (приоритет / область) |
| Бюджет / таймаут | `<time_budget_min> мин` (`S` ~20м, `M` ~40м, `L` ~60–90м) |
| Коммиты (`base..end`) | `<base_sha>..<end_sha>` (`git diff --stat`: `<files>`, `+<ins>/-<del>`) |
| Движок и версия | `<engine>` |
| Модель / квант / drafter | `<model>` / `<quant>` / `<drafter>` |
| Контекст / KV / флаги | `-c <ctx> -fa on -ctk <kv> -ctv <kv>` |
| Сэмплинг / thinking | `temp=<temp>`, `reasoning=<reasoning>` |
| Харнесс | `ezh` + `pi <ver>` |
| Проверка сети | `lsof -a`: исключительно `127.0.0.1:8080` |

## 2. Итоговые метрики

| Метрика | Значение |
| --- | ---: |
| Статус (`PASS / PARTIAL / FAIL`) | `...` |
| Wall-clock (всего) | `...` |
| Active LLM time (без пауз) | `...` |
| `pp` avg / `tg` avg (med) | `... / ... t/s` |
| Пиковый контекст (`%` от `n_ctx`) | `... tok (...%)` |
| Cache hit % | `...%` |
| Ходы / Tool calls / Tool errors / Truncated | `... / ... / ... / ...` |
| Макс. запрос (сек) | `...s` |
| `swap_delta_mb` (до → после) | `... MB` |

## 3. Заметки и грабли

- Что сработало хорошо / где модель тормозила или ошибалась:
- Были ли ручные вмешательства, откаты или паузы (честно фиксировать!):
- Сырые артефакты и `reproduce.md`: [benchmarks/artifacts/YYYY-MM-DD-ezh-pi-<tag>/](./artifacts/YYYY-MM-DD-ezh-pi-<tag>/)
