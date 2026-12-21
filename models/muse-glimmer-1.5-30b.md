---
title: "meta-models/Muse-Glimmer-1.5-30B"
date: 2026-12-21
family: "Muse Glimmer 1.5"
params: "29.6B dense (27.85B text + ~1.8B ViT-G/14)"
quant: "UD-Q6_K_XL (24.43 GiB) / INT4-Q4_K (14.60 GiB) + DFlash-2 (1.9 GB)"
engine: "llama.cpp 1.2.0"
context_length: "1M+ (проверено на 32K)"
source: "https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B"
tags: [model, muse-glimmer, dense, vision, coding, agents, dflash2]
---

# `meta-models/Muse-Glimmer-1.5-30B`

## Кратко

- **Источник (Hugging Face):** [meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) (Apache 2.0), GGUF: [meta-models/Muse-Glimmer-1.5-30B-GGUF](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF), [unsloth/Muse-Glimmer-1.5-30B-GGUF](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF).
- **Архитектура:** dense causal transformer (52 слоя, гибридный attention `[Local, Local, Local, Global]`, `SWA=2048`, 13 global + 39 local слоёв, `GQA 32/2`) + `~1.8B` ViT-G/14 vision encoder.
- **Формат / квантизация (проверено):**
  - `unsloth UD-Q6_K_XL`: **`24.43 GiB`** (`27.9 GiB` RSS с DFlash-2 и `-c 32768 q8_0 KV`) — **основной выбор на 48 GB**.
  - `meta-models INT4-Q4_K`: **`14.60 GiB`** (`18.1 GiB` RSS с DFlash-2) — запас по памяти для >32K контекста и тяжёлых фоновых задач.
  - `unsloth UD-Q4_K_XL`: **`14.60 GiB`** (`17.9 GiB` RSS с DFlash-2).
  - Companion drafter: `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (`1.9 GB`, 5 слоёв, `~2.8B`).
- **Назначение:** локальные кодинг-агенты, многоходовой tool-calling, сложный reasoning (`low`/`medium`/`high`/`xhigh`), мультимодальность (изображения/видео).

## Команда / конфиг запуска

```bash
llama-server \
  -m Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf \
  --model-draft dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf \
  --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999 \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 \
  --metrics
```

Для `INT4-Q4_K` заменить `-m` на `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`.

## Параметры сэмплинга

Рекомендуемые значения от Meta (`generation_config.json`):
- `temperature`: `1.0` (в наших тестах для сопоставимости с `Qwen4` использовался `0.0`)
- `top_p`: `0.95`
- `top_k`: `64`
- `reasoning_effort`: по умолчанию `xhigh` (для быстрых ответов можно передавать `low`/`medium` через `chat_template_kwargs`).

## Впечатления

### Плюсы
- **Отличная дисциплина tool-calling:** **`12/12 (100%)`** и **`0` ошибок инструментов** из `102` вызовов на `Agent Suite v1` (`pi`: `6/6`, `0/42`, `486.98s`; `opencode`: `6/6`, `0/60`, `1 021.89s`, `0` таймаутов при `480s`).
- **Высокое качество кода на 6-bit:** `UD-Q6_K_XL` набрал **`15/16 (93.8%)`** (`6/6` `coding`, `4/4` `ifeval`, `2/2` `extraction`) в `Eval Suite v1`.
- **DFlash-2 творит чудеса на dense 30B:** ускоряет `UD-Q6_K_XL` с `9.9 t/s` до **`23–47 t/s`** (`2.5×` в среднем на реальных задачах), почти сравнивая его по скорости с 4-битным квантом.
- **Один drafter подходит ко всем квантам:** официальный `dflash-INT4-Q4_K` работает и с `unsloth UD-Q4_K_XL`, и с `UD-Q6_K_XL`.

### Минусы / ограничения
- **Dense-модель медленнее MoE (`Qwen4-35B-A3B`) на M5 Pro:** в `Agent Suite v1` `487s` vs `124–137s` на `pi` (`3.5–3.9×` медленнее) и `1 022s` vs `409–633s` на `opencode` (`1.6–2.5×` медленнее, но без таймаутов).
- **Слабый prefill по сравнению с MoE:** `286–376 t/s` против `~1 140–1 855 t/s` у `Qwen4-35B-A3B`.
- **`UD-Q6_K_XL` занимает `27.9 GiB` RSS:** на последней задаче агентского бенчмарка зафиксирован `swap_d = +773 MB` при параллельной фоновой нагрузке ОС.
- На `llama.cpp 1.2.0` ещё нет `--cache-type-k-swa` (PR `#35154`).

## Где хорошо себя показала

- Кодинг и агентские задачи, где **надёжность важнее максимальной скорости** (`pi` + `UD-Q6_K_XL + DFlash-2`).
- Структурированный вывод (`JSON`, `CSV`, спецификации), где DFlash-2 даёт максимальный acceptance rate (`37–52 t/s`).

## Ссылки

- Отчёт сравнения квантов и DFlash-2: [2026-12-21-muse-glimmer-1.5-30b-quants-dflash.md](../benchmarks/2026-12-21-muse-glimmer-1.5-30b-quants-dflash.md)
- Сырые артефакты и воспроизведение: [artifacts/2026-12-21-muse-glimmer-1.5-30b/](../benchmarks/artifacts/2026-12-21-muse-glimmer-1.5-30b/)
