---
title: "Сравнение пула моделей на 48 GB: Gemma 4 (26B-A4B / 31B + MTP) и Inkling-2-Mini"
date: 2026-12-22
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "llama.cpp 1.2.0 (build 13368, commit 7b923e60a)"
tags: [benchmark, model-pool, gemma4, inkling2, mtp, llama-cpp, eval, agent]
---

# Замер: пул моделей под 48 GB (`Gemma 4 26B-A4B-it`, `Gemma 4 31B-it + MTP`, `Inkling-2-Mini`, `Qwen3.6-35B-A3B`)

## Окружение

- **Железо:** Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory (`recommendedMaxWorkingSetSize = 40 200.90 MB`, `iogpu.wired_limit_mb = 0`)
- **Движок и версия:** `llama.cpp 1.2.0` (`build 13368`, commit `7b923e60a`, Homebrew)
- **Общие флаги:** `--offline --host 127.0.0.1 --port 8080 -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics`
- **Свободно на диске после всех загрузок:** **`318 GiB`**.

## 1. HTTP API (`configs/bench-http-api.py --suite standard`, `max_tokens=128`, `temp=0.0`)

| Модель (квант / режим) | Тип | Short `~512–600t` (`pp` / `tg`) | Medium `~4K` (`pp` / `tg`) | Long `~15–17K` (`pp` / `tg`) | Prefix cache (`cold → warm`) | RSS (before / after) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **`Qwen3.6-35B-A3B`** (`UD-Q4_K_XL`) | MoE `35B/3B` | **`1 265.1`** / **`64.7 t/s`** | **`1 514.7`** / **`59.6 t/s`** | **`1 339.1`** / **`52.3 t/s`** | `12.36s → 162.7 ms` (`76.0×`) | `21.7` / `23.9 GiB` |
| **`Gemma 4 26B-A4B-it`** (`UD-Q4_K_XL`) | MoE `26B/4B` | `816.3` / `53.9 t/s` | `1 288.2` / `49.2 t/s` | `1 194.8` / `42.3 t/s` | `13.86s → 255.8 ms` (`54.2×`) | **`16.9` / `19.5 GiB`** |
| `Gemma 4 31B-it` (`UD-Q4_K_XL`, без MTP) | Dense `31B` | `207.4` / `11.9 t/s` | `263.4` / `11.5 t/s` | `239.9` / `10.0 t/s` | `71.22s → 977.6 ms` (`72.9×`) | `20.0` / `29.4 GiB` |
| **`Gemma 4 31B-it` (`UD-Q4_K_XL` + MTP)** | Dense `31B` + MTP | `231.4` / **`29.3 t/s`** | `283.9` / **`27.3 t/s`** | `260.8` / **`17.2 t/s`** | `66.10s → 863.2 ms` (`76.6×`) | `20.8` / `30.2 GiB` |
| `Inkling-2-Mini` (`IQ4_NL`) | Looped MoE `26.4B/3.4B` | `214.7` / `19.7 t/s` | `102.9` / `13.7 t/s` | **`60.1`** / **`8.0 t/s`** | `249.16s → 1 648.8 ms` (`151.1×`) | `17.5` / `20.2 GiB` |

*Для ориентира (`llama-server 1.2.0`):*
- `Qwen4-35B-A3B` (`UD-Q4_K_XL`): `~960–1 010 t/s` prefill, **`52.4–53.4 t/s`** decode без просадки на `16K`, warm `173 ms`.
- `Muse-Glimmer-1.5-30B` (`UD-Q6_K_XL` + `DFlash-2`): без drafter `9.9 t/s`; с `DFlash-2` — **`24.7 t/s`** avg (пик `46.8 t/s`).

## 2. Качество (`Eval Suite v1`, 16 задач, `max_tokens=4096`, `temp=0.0`)

| Модель | `coding` | `ifeval` | `math_logic` | `extraction` | **Итого** | Причина фейлов |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `Qwen4-35B-A3B` (`UD-Q4_K_XL`, референс) | **6/6** | **4/4** | **3/4** | **2/2** | **15/16 (93.8%)** | 1× `length` (`math_combinatorics`) |
| `Muse-Glimmer-1.5-30B` (`UD-Q6_K_XL` + `DFlash-2`, референс) | **6/6** | **4/4** | **3/4** | **2/2** | **15/16 (93.8%)** | 1× `length` (`math_combinatorics`) |
| **`Inkling-2-Mini`** (`IQ4_NL`) | 5/6 | **4/4** | **3/4** | **2/2** | **14/16 (87.5%)** | 2× `length` (`code_expr_eval`, `math_combinatorics`) |
| **`Gemma 4 31B-it`** (`UD-Q4_K_XL` + MTP) | 5/6 | **4/4** | 2/4 | **2/2** | **13/16 (81.2%)** | 2× `length` + `eval()` в `code_expr_eval` |
| `Gemma 4 31B-it` (`UD-Q4_K_XL`, без MTP) | 5/6 | **4/4** | *timeout* | *—* | *9/10 (прервано)* | 300s HTTP timeout на `math_combinatorics` |
| **`Gemma 4 26B-A4B-it`** (`UD-Q4_K_XL`) | 4/6 | 3/4 | 1/4 | **2/2** | **10/16 (62.5%)** | **Все 6 — `finish=length`** (overthinking) |
| **`Qwen3.6-35B-A3B`** (`UD-Q4_K_XL`) | 2/6 | 3/4 | 1/4 | **2/2** | **8/16 (50.0%)** | **Все 8 — `finish=length`** (overthinking) |

## 3. Агентский бенчмарк (`Agent Suite v1`, `pi v1.5.2`, 6 задач, timeout `240s`)

| Модель | Pass | Wall-clock (s) | Turns | Tools | Tool errs | Swap delta (run) |
| --- | :---: | ---: | ---: | ---: | ---: | --- |
| `Qwen4-35B-A3B` (`UD-Q4_K_XL`, референс) | **6/6** | **`123.86s`** | — | — | — | `≤ 0` |
| **`Qwen3.6-35B-A3B`** (`UD-Q4_K_XL`) | 5/6 | `262.80s` | 54 | 70 | `14` | `≤ 0` |
| **`Gemma 4 26B-A4B-it`** (`UD-Q4_K_XL`) | **6/6** | **`382.46s`** | 59 | 53 | 5 | `≤ 0` |
| `Muse-Glimmer-1.5-30B` (`UD-Q6_K_XL` + `DFlash-2`, референс) | **6/6** | `486.98s` | — | — | **`0`** | `≤ 0` |
| **`Gemma 4 31B-it`** (`UD-Q4_K_XL` + MTP) | **6/6** | `502.30s` | 54 | 48 | **`1`** | `1.47G → 6.83G` |
| **`Inkling-2-Mini`** (`IQ4_NL`) | **6/6** | `802.06s` | **`36`** | **`32`** | 2 | `≤ 0` |

*Примечание:* у `Inkling-2-Mini` задача `implement_from_spec` завершилась ровно на границе `240.01s` (все проверки пройдены).

## Выводы

1. **`Qwen4-35B-A3B` (`UD-Q4_K_XL` / `Strata`) остаётся безусловным лидером общего рейтинга на 48 GB:** единственная модель, которая сочетает `15/16` в `Eval Suite v1`, `6/6` за `123.86s` в `pi` и отсутствие просадки скорости на длинном контексте.
2. **MTP для dense `Gemma 4 31B-it` — такой же must-have, как `DFlash-2` для `Muse-Glimmer-1.5-30B`:** drafter `514.7 MB` ускоряет генерацию в **`1.7–2.5×`** (`11.9 → 29.3 t/s` на `short`, `11.5 → 27.3 t/s` на `4K`, `10.0 → 17.2 t/s` на `17K`) при `+0.8 GiB` стартового RSS. При этом `31B + MTP` точнее `26B-A4B` (`13/16` vs `10/16`) и чище по tool-calling (`1` vs `5` ошибок).
3. **`Gemma 4 26B-A4B-it` — самый практичный из трёх новых кандидатов по памяти и скорости:** `16.9–19.5 GiB` RSS, `42–54 t/s`, `1 195–1 288 t/s` prefill и `6/6` в `pi` за `382.46s` без свопа; главный минус — сильное overthinking при `max_tokens=4096`.
4. **`Inkling-2-Mini` (`IQ4_NL`) удивила качеством, но не подходит для длинных промптов в `llama.cpp 1.2.0`:** **`14/16`** в `Eval Suite v1` и рекордные **`36` turns / `32` tools** в `pi` (`6/6`), но на `15.3K` cold prompt prefill обваливается до **`60.1 t/s`** (`TTFT = 254.6s`), decode — до **`8.0 t/s`**.
5. **`Qwen3.6-35B-A3B` (`UD-Q4_K_XL`) доказала огромный прогресс поколения `Qwen4`:** по сырой скорости `Qwen3.6` даже быстрее `Qwen4` на `llama-server` (`1 339–1 515 t/s` prefill, **`64.7 t/s`** short / `52.3 t/s` @ 16K, `21.7–23.9 GiB` RSS), но в `Eval Suite v1` тонет в overthinking (`8/16`, все 8 — `length` на `4096` tok), а в `pi` падает на `implement_from_spec` (`5/6`, `262.80s`, `14` tool errors).

## Артефакты и воспроизведение

- [reproduce.md](./artifacts/2026-12-22-model-pool/reproduce.md)
- [`artifacts/2026-12-22-model-pool/gemma-4-26b-a4b-ud-q4kxl/`](./artifacts/2026-12-22-model-pool/gemma-4-26b-a4b-ud-q4kxl/)
- [`artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl/`](./artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl/)
- [`artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl-mtp/`](./artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl-mtp/)
- [`artifacts/2026-12-22-model-pool/inkling-2-mini-iq4nl/`](./artifacts/2026-12-22-model-pool/inkling-2-mini-iq4nl/)
- [`artifacts/2026-12-22-model-pool/qwen3.6-35b-a3b-ud-q4kxl/`](./artifacts/2026-12-22-model-pool/qwen3.6-35b-a3b-ud-q4kxl/)
